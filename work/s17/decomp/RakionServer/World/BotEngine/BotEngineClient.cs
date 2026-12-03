using System;
using System.Buffers.Binary;
using System.IO;
using System.IO.Pipes;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;

namespace RakionServer.World.BotEngine;

internal sealed class BotEngineClient : IAsyncDisposable
{
	private readonly NamedPipeClientStream _pipe;

	private readonly SemaphoreSlim _requestGate = new SemaphoreSlim(1, 1);

	private int _correlation;

	private BotEngineClient(NamedPipeClientStream pipe)
	{
		_pipe = pipe;
	}

	public static async Task<BotEngineClient> ConnectAsync(string pipeName, TimeSpan timeout, CancellationToken cancellationToken)
	{
		NamedPipeClientStream pipe = new NamedPipeClientStream(".", pipeName, PipeDirection.InOut, PipeOptions.Asynchronous);
		using CancellationTokenSource timeoutSource = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
		timeoutSource.CancelAfter(timeout);
		try
		{
			await pipe.ConnectAsync(timeoutSource.Token).ConfigureAwait(continueOnCapturedContext: false);
			return new BotEngineClient(pipe);
		}
		catch
		{
			await pipe.DisposeAsync().ConfigureAwait(continueOnCapturedContext: false);
			throw;
		}
	}

	public async Task<BotEngineHello> HelloAsync(CancellationToken cancellationToken)
	{
		BotEngineFrame botEngineFrame = await RequestAsync(BotEngineProtocol.MessageType.Hello, ReadOnlyMemory<byte>.Empty, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		if (botEngineFrame.Payload.Length != 12)
		{
			throw new InvalidDataException("Hello del Bot Engine Host tiene tamaño no válido.");
		}
		return new BotEngineHello(BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload), (BotEngineProtocol.Capability)BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload.AsSpan(4)), BinaryPrimitives.ReadUInt16LittleEndian(botEngineFrame.Payload.AsSpan(8)));
	}

	public async Task LoadFieldAsync(BotEngineFieldRequest request, CancellationToken cancellationToken)
	{
		byte[] array = BotEngineFrameCodec.EncodeLoadField(request.FieldId, request.MaximumBots, request.MapId, request.Mode, request.WorldName);
		BotEngineFrame botEngineFrame = await RequestAsync(BotEngineProtocol.MessageType.LoadField, array, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		if (botEngineFrame.Payload.Length != 8 || BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload) != request.FieldId || BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload.AsSpan(4)) != request.MaximumBots)
		{
			throw new InvalidDataException("LoadField no confirmó field/capacidad.");
		}
	}

	public async Task<BotEngineBot> AddBotAsync(BotEngineBotRequest request, CancellationToken cancellationToken)
	{
		BotEngineFrame botEngineFrame = await RequestAsync(BotEngineProtocol.MessageType.AddBot, BotEngineFrameCodec.EncodeAddBot(request), cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		if (botEngineFrame.Payload.Length != 12)
		{
			throw new InvalidDataException("AddBot devolvió payload no válido.");
		}
		BotEngineBot result = new BotEngineBot(BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload), BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload.AsSpan(4)), BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload.AsSpan(8)));
		if (result.BotId != request.BotId || result.Capacity == 0 || result.ActivePlayers == 0 || result.ActivePlayers > result.Capacity)
		{
			throw new InvalidDataException("AddBot no confirmó identidade y capacidad del player.");
		}
		return result;
	}

	public async Task<BotEngineHealth> PingAsync(CancellationToken cancellationToken)
	{
		BotEngineFrame botEngineFrame = await RequestAsync(BotEngineProtocol.MessageType.Ping, ReadOnlyMemory<byte>.Empty, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		if (botEngineFrame.Payload.Length != 16)
		{
			throw new InvalidDataException("Ping del Bot Engine Host tiene tamaño no válido.");
		}
		return new BotEngineHealth(BinaryPrimitives.ReadUInt64LittleEndian(botEngineFrame.Payload), BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload.AsSpan(8)), BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload.AsSpan(12)));
	}

	public async Task<BotEngineTick> TickAsync(uint frameCount, CancellationToken cancellationToken)
	{
		BotEngineFrame botEngineFrame = await RequestAsync(BotEngineProtocol.MessageType.Tick, BotEngineFrameCodec.EncodeTick(frameCount), cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		if (botEngineFrame.Payload.Length != 8)
		{
			throw new InvalidDataException("Tick devolvió payload no válido.");
		}
		BotEngineTick result = new BotEngineTick(BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload), BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload.AsSpan(4)));
		if (result.FrameCount != frameCount)
		{
			throw new InvalidDataException("Tick no confirmó los frames solicitados.");
		}
		return result;
	}

	public async Task<BotEnginePlayerSnapshot> SnapshotAsync(uint botId, CancellationToken cancellationToken)
	{
		BotEngineFrame botEngineFrame = await RequestAsync(BotEngineProtocol.MessageType.Snapshot, BotEngineFrameCodec.EncodeSnapshot(botId), cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		if (botEngineFrame.Payload.Length != 36)
		{
			throw new InvalidDataException("Snapshot devolvió payload no válido.");
		}
		uint num = BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload);
		uint num2 = BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload.AsSpan(4));
		float[] array = ReadSnapshotValues(botEngineFrame.Payload);
		if (num != botId || num2 > 3 || array.Any((float value) => !float.IsFinite(value)))
		{
			throw new InvalidDataException("Snapshot devolvió estado no válido.");
		}
		return new BotEnginePlayerSnapshot(num, (num2 & 1) != 0, (num2 & 2) != 0, array[0], array[1], array[2], array[3], array[4], array[5], array[6]);
	}

	public async Task<BotEngineInputResult> ApplyInputAsync(uint botId, BotEngineInput input, CancellationToken cancellationToken)
	{
		BotEngineFrame botEngineFrame = await RequestAsync(BotEngineProtocol.MessageType.Input, BotEngineFrameCodec.EncodeInput(botId, input), cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		if (botEngineFrame.Payload.Length != 8)
		{
			throw new InvalidDataException("Input devolvió payload no válido.");
		}
		BotEngineInputResult result = new BotEngineInputResult(BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload), (BotEngineInput)BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload.AsSpan(4)));
		if (result.BotId != botId || result.Input != input)
		{
			throw new InvalidDataException("Input no confirmó bot/flags.");
		}
		return result;
	}

	public async Task<uint> AimAsync(BotEngineAim aim, CancellationToken cancellationToken)
	{
		BotEngineFrame botEngineFrame = await RequestAsync(BotEngineProtocol.MessageType.Aim, BotEngineFrameCodec.EncodeAim(aim), cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		if (botEngineFrame.Payload.Length != 4)
		{
			throw new InvalidDataException("Aim devolvió payload no válido.");
		}
		uint num = BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload);
		if (num != aim.BotId)
		{
			throw new InvalidDataException("Aim no confirmó el bot.");
		}
		return num;
	}

	public async Task<BotEngineLifecycleResult> SetLifecycleAsync(uint botId, BotEngineLifecycle state, CancellationToken cancellationToken)
	{
		BotEngineFrame botEngineFrame = await RequestAsync(BotEngineProtocol.MessageType.Lifecycle, BotEngineFrameCodec.EncodeLifecycle(botId, state), cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		if (botEngineFrame.Payload.Length != 8)
		{
			throw new InvalidDataException("Lifecycle devolvió payload no válido.");
		}
		BotEngineLifecycleResult result = new BotEngineLifecycleResult(BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload), (BotEngineLifecycle)BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload.AsSpan(4)));
		if (result.BotId != botId || result.State != state)
		{
			throw new InvalidDataException("Lifecycle no confirmó bot/estado.");
		}
		return result;
	}

	public async Task<BotEngineDamageReactionResult> ApplyDamageReactionAsync(uint botId, byte attackerSeat, CancellationToken cancellationToken)
	{
		BotEngineFrame botEngineFrame = await RequestAsync(BotEngineProtocol.MessageType.DamageReaction, BotEngineFrameCodec.EncodeDamageReaction(botId, attackerSeat), cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		if (botEngineFrame.Payload.Length != 8)
		{
			throw new InvalidDataException("DamageReaction devolvió payload no válido.");
		}
		BotEngineDamageReactionResult result = new BotEngineDamageReactionResult(BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload), checked((byte)BinaryPrimitives.ReadUInt32LittleEndian(botEngineFrame.Payload.AsSpan(4))));
		if (result.BotId != botId || result.AttackerSeat != attackerSeat)
		{
			throw new InvalidDataException("DamageReaction no confirmó bot/atacante.");
		}
		return result;
	}

	public async Task ShutdownAsync(CancellationToken cancellationToken)
	{
		if ((await RequestAsync(BotEngineProtocol.MessageType.Shutdown, ReadOnlyMemory<byte>.Empty, cancellationToken).ConfigureAwait(continueOnCapturedContext: false)).Payload.Length != 0)
		{
			throw new InvalidDataException("Shutdown retornou payload inesperado.");
		}
	}

	private async Task<BotEngineFrame> RequestAsync(BotEngineProtocol.MessageType type, ReadOnlyMemory<byte> payload, CancellationToken cancellationToken)
	{
		await _requestGate.WaitAsync(cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		try
		{
			uint correlation = (uint)Interlocked.Increment(ref _correlation);
			byte[] array = BotEngineFrameCodec.EncodeRequest(type, correlation, payload.Span);
			await _pipe.WriteAsync(array, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			await _pipe.FlushAsync(cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			BotEngineFrame result = await BotEngineFrameCodec.ReadResponseAsync(_pipe, type, correlation, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			if (result.Status != 0)
			{
				throw new BotEngineException(type, result.Status);
			}
			return result;
		}
		finally
		{
			_requestGate.Release();
		}
	}

	private static float[] ReadSnapshotValues(ReadOnlySpan<byte> payload)
	{
		float[] array = new float[7];
		for (int i = 0; i < array.Length; i++)
		{
			int num = i;
			int num2 = 8 + i * 4;
			array[num] = BinaryPrimitives.ReadSingleLittleEndian(payload.Slice(num2, payload.Length - num2));
		}
		return array;
	}

	public async ValueTask DisposeAsync()
	{
		_requestGate.Dispose();
		await _pipe.DisposeAsync().ConfigureAwait(continueOnCapturedContext: false);
	}
}
