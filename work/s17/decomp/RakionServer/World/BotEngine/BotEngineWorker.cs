using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using RakionServer.Common;

namespace RakionServer.World.BotEngine;

internal sealed class BotEngineWorker : IAsyncDisposable
{
	private sealed record HostProcess(Process Process, Task StandardOutput, Task StandardError);

	private sealed record LaunchContext(BotEngineWorkerOptions Options, BotEngineFieldRequest Field, string PipeName);

	private readonly BotEngineClient _client;

	private readonly HostProcess _host;

	private readonly TimeSpan _shutdownTimeout;

	private int _stopped;

	public BotEngineFieldRequest Field { get; }

	public int ProcessId { get; }

	public bool IsRunning
	{
		get
		{
			if (Volatile.Read(ref _stopped) != 0)
			{
				return false;
			}
			try
			{
				return !_host.Process.HasExited;
			}
			catch (InvalidOperationException)
			{
				return false;
			}
		}
	}

	private BotEngineWorker(BotEngineClient client, HostProcess host, TimeSpan shutdownTimeout, BotEngineFieldRequest field)
	{
		_client = client;
		_host = host;
		_shutdownTimeout = shutdownTimeout;
		Field = field;
		ProcessId = host.Process.Id;
	}

	public static async Task<BotEngineWorker> StartAsync(BotEngineWorkerOptions options, BotEngineFieldRequest field, CancellationToken cancellationToken)
	{
		Validate(options);
		LaunchContext launchContext = new LaunchContext(options, field, CreatePipeName(field.FieldId));
		HostProcess host = StartProcess(options, launchContext.PipeName, field.FieldId);
		BotEngineClient client = null;
		try
		{
			client = await ConnectAndInitializeAsync(host, launchContext, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			Log.Ok("bot-engine", "field={0} host x86 ativo pid={1}", field.FieldId, host.Process.Id);
			return new BotEngineWorker(client, host, options.ShutdownTimeout, field);
		}
		catch (Exception ex)
		{
			Log.Error("bot-engine", "field={0} falló al iniciar host: {1}", field.FieldId, ex.Message);
			if (client != null)
			{
				await client.DisposeAsync().ConfigureAwait(continueOnCapturedContext: false);
			}
			await TerminateAsync(host).ConfigureAwait(continueOnCapturedContext: false);
			throw;
		}
	}

	public Task<BotEngineHealth> PingAsync(CancellationToken cancellationToken)
	{
		return _client.PingAsync(cancellationToken);
	}

	public Task<BotEngineBot> AddBotAsync(BotEngineBotRequest request, CancellationToken cancellationToken)
	{
		return _client.AddBotAsync(request, cancellationToken);
	}

	public Task<BotEngineTick> TickAsync(uint frameCount, CancellationToken cancellationToken)
	{
		return _client.TickAsync(frameCount, cancellationToken);
	}

	public Task<BotEnginePlayerSnapshot> SnapshotAsync(uint botId, CancellationToken cancellationToken)
	{
		return _client.SnapshotAsync(botId, cancellationToken);
	}

	public Task<BotEngineInputResult> ApplyInputAsync(uint botId, BotEngineInput input, CancellationToken cancellationToken)
	{
		return _client.ApplyInputAsync(botId, input, cancellationToken);
	}

	public Task<uint> AimAsync(BotEngineAim aim, CancellationToken cancellationToken)
	{
		return _client.AimAsync(aim, cancellationToken);
	}

	public Task<BotEngineLifecycleResult> SetLifecycleAsync(uint botId, BotEngineLifecycle state, CancellationToken cancellationToken)
	{
		return _client.SetLifecycleAsync(botId, state, cancellationToken);
	}

	public Task<BotEngineDamageReactionResult> ApplyDamageReactionAsync(uint botId, byte attackerSeat, CancellationToken cancellationToken)
	{
		return _client.ApplyDamageReactionAsync(botId, attackerSeat, cancellationToken);
	}

	public async Task StopAsync(CancellationToken cancellationToken)
	{
		if (Interlocked.Exchange(ref _stopped, 1) != 0)
		{
			return;
		}
		using CancellationTokenSource timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
		timeout.CancelAfter(_shutdownTimeout);
		try
		{
			_ = 1;
			try
			{
				if (!_host.Process.HasExited)
				{
					await _client.ShutdownAsync(timeout.Token).ConfigureAwait(continueOnCapturedContext: false);
				}
				await _host.Process.WaitForExitAsync(timeout.Token).ConfigureAwait(continueOnCapturedContext: false);
			}
			catch (Exception ex) when (ex is OperationCanceledException || ex is IOException || ex is BotEngineException)
			{
				Log.Warn("bot-engine", "field={0} cierre forzado: {1}", Field.FieldId, ex.Message);
				Kill(_host.Process);
			}
		}
		finally
		{
			try
			{
				await _client.DisposeAsync().ConfigureAwait(continueOnCapturedContext: false);
			}
			finally
			{
				await AwaitPumpsAsync(_host.StandardOutput, _host.StandardError).ConfigureAwait(continueOnCapturedContext: false);
				_host.Process.Dispose();
			}
		}
	}

	public async ValueTask DisposeAsync()
	{
		await StopAsync(CancellationToken.None).ConfigureAwait(continueOnCapturedContext: false);
	}

	private static async Task<BotEngineClient> ConnectAndInitializeAsync(HostProcess host, LaunchContext launch, CancellationToken cancellationToken)
	{
		using CancellationTokenSource timeout = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
		timeout.CancelAfter(launch.Options.StartupTimeout);
		BotEngineClient client = await BotEngineClient.ConnectAsync(launch.PipeName, launch.Options.StartupTimeout, timeout.Token).ConfigureAwait(continueOnCapturedContext: false);
		try
		{
			ValidateHello(await client.HelloAsync(timeout.Token).ConfigureAwait(continueOnCapturedContext: false), host.Process.Id);
			await client.LoadFieldAsync(launch.Field, timeout.Token).ConfigureAwait(continueOnCapturedContext: false);
			return client;
		}
		catch
		{
			await client.DisposeAsync().ConfigureAwait(continueOnCapturedContext: false);
			throw;
		}
	}

	private static HostProcess StartProcess(BotEngineWorkerOptions options, string pipeName, uint fieldId)
	{
		Process process = Process.Start(new ProcessStartInfo
		{
			FileName = Path.GetFullPath(options.HostPath),
			WorkingDirectory = Path.GetDirectoryName(Path.GetFullPath(options.HostPath)),
			UseShellExecute = false,
			CreateNoWindow = true,
			RedirectStandardOutput = true,
			RedirectStandardError = true,
			ArgumentList = 
			{
				"--client-root",
				Path.GetFullPath(options.ClientRoot),
				"--pipe",
				pipeName
			}
		}) ?? throw new InvalidOperationException("Bot Engine Host no inició.");
		return new HostProcess(process, PumpAsync(process.StandardOutput, fieldId, isError: false), PumpAsync(process.StandardError, fieldId, isError: true));
	}

	private static async Task PumpAsync(StreamReader reader, uint fieldId, bool isError)
	{
		while (true)
		{
			string text = await reader.ReadLineAsync().ConfigureAwait(continueOnCapturedContext: false);
			if (text != null)
			{
				if (isError)
				{
					Log.Warn("bot-engine", "field={0} host: {1}", fieldId, text);
				}
				else
				{
					Log.Debug("bot-engine", "field={0} host: {1}", fieldId, text);
				}
				continue;
			}
			break;
		}
	}

	private static void Validate(BotEngineWorkerOptions options)
	{
		if (!File.Exists(options.HostPath))
		{
			throw new FileNotFoundException("BotEngineHost.exe no encontrado.", options.HostPath);
		}
		if (!Directory.Exists(options.ClientRoot))
		{
			throw new DirectoryNotFoundException("ClientRoot no encontrado: " + options.ClientRoot);
		}
		if (options.StartupTimeout <= TimeSpan.Zero || options.ShutdownTimeout <= TimeSpan.Zero)
		{
			throw new ArgumentOutOfRangeException("options", "Timeouts devem ser positivos.");
		}
	}

	private static void ValidateHello(BotEngineHello hello, int processId)
	{
		if (hello.ProcessId != (uint)processId || hello.ProtocolVersion != 7 || (hello.Capabilities & (BotEngineProtocol.Capability.EngineBootstrap | BotEngineProtocol.Capability.NativeWorld | BotEngineProtocol.Capability.NativePlayerSources | BotEngineProtocol.Capability.NativeSnapshots | BotEngineProtocol.Capability.NativeInputs | BotEngineProtocol.Capability.NativeTargeting | BotEngineProtocol.Capability.NativeLifecycle | BotEngineProtocol.Capability.NativeDamageReactions)) != (BotEngineProtocol.Capability.EngineBootstrap | BotEngineProtocol.Capability.NativeWorld | BotEngineProtocol.Capability.NativePlayerSources | BotEngineProtocol.Capability.NativeSnapshots | BotEngineProtocol.Capability.NativeInputs | BotEngineProtocol.Capability.NativeTargeting | BotEngineProtocol.Capability.NativeLifecycle | BotEngineProtocol.Capability.NativeDamageReactions))
		{
			throw new InvalidDataException("Handshake del Bot Engine Host no atende al contrato obligatorio.");
		}
	}

	private static string CreatePipeName(uint fieldId)
	{
		return $"orbh-{Environment.ProcessId}-{fieldId}-{Guid.NewGuid():N}";
	}

	private static async Task TerminateAsync(HostProcess host)
	{
		Kill(host.Process);
		await AwaitPumpsAsync(host.StandardOutput, host.StandardError).ConfigureAwait(continueOnCapturedContext: false);
		host.Process.Dispose();
	}

	private static void Kill(Process process)
	{
		try
		{
			if (!process.HasExited)
			{
				process.Kill(entireProcessTree: true);
			}
		}
		catch (InvalidOperationException)
		{
		}
	}

	private static async Task AwaitPumpsAsync(Task output, Task error)
	{
		try
		{
			global::_003C_003Ey__InlineArray2<Task> buffer = default(global::_003C_003Ey__InlineArray2<Task>);
			global::_003CPrivateImplementationDetails_003E.InlineArrayElementRef<global::_003C_003Ey__InlineArray2<Task>, Task>(ref buffer, 0) = output;
			global::_003CPrivateImplementationDetails_003E.InlineArrayElementRef<global::_003C_003Ey__InlineArray2<Task>, Task>(ref buffer, 1) = error;
			await Task.WhenAll(global::_003CPrivateImplementationDetails_003E.InlineArrayAsReadOnlySpan<global::_003C_003Ey__InlineArray2<Task>, Task>(in buffer, 2)).ConfigureAwait(continueOnCapturedContext: false);
		}
		catch (IOException)
		{
		}
	}
}
