using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using RakionServer.Common;

namespace RakionServer.World.BotEngine;

internal sealed class BotEngineSupervisor : IAsyncDisposable
{
	private readonly BotEngineWorkerOptions _options;

	private readonly Dictionary<uint, Task<BotEngineWorker>> _workers = new Dictionary<uint, Task<BotEngineWorker>>();

	private readonly object _gate = new object();

	private bool _disposed;

	public int Count
	{
		get
		{
			lock (_gate)
			{
				return _workers.Count;
			}
		}
	}

	public BotEngineSupervisor(BotEngineWorkerOptions options)
	{
		_options = options;
	}

	public async Task<BotEngineWorker> StartFieldAsync(BotEngineFieldRequest field, CancellationToken cancellationToken)
	{
		Task<BotEngineWorker> start;
		lock (_gate)
		{
			ObjectDisposedException.ThrowIf(_disposed, this);
			if (!_workers.TryGetValue(field.FieldId, out start))
			{
				start = BotEngineWorker.StartAsync(_options, field, cancellationToken);
				_workers.Add(field.FieldId, start);
			}
		}
		BotEngineWorker botEngineWorker;
		try
		{
			botEngineWorker = await start.ConfigureAwait(continueOnCapturedContext: false);
		}
		catch
		{
			RemoveIfSame(field.FieldId, start);
			throw;
		}
		if (botEngineWorker.Field != field)
		{
			throw new InvalidOperationException($"Field {field.FieldId} ya tiene outro contrato de host.");
		}
		return botEngineWorker;
	}

	public async Task<BotEngineHealth> PingFieldAsync(uint fieldId, CancellationToken cancellationToken)
	{
		Task<BotEngineWorker> value;
		lock (_gate)
		{
			if (!_workers.TryGetValue(fieldId, out value))
			{
				throw new KeyNotFoundException($"Field {fieldId} no tiene Bot Engine Host.");
			}
		}
		return await (await value.ConfigureAwait(continueOnCapturedContext: false)).PingAsync(cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
	}

	public async Task StopFieldAsync(uint fieldId, CancellationToken cancellationToken)
	{
		Task<BotEngineWorker> value;
		lock (_gate)
		{
			if (!_workers.Remove(fieldId, out value))
			{
				return;
			}
		}
		await StopWorkerAsync(fieldId, value, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
	}

	public async Task StopAllAsync(CancellationToken cancellationToken)
	{
		KeyValuePair<uint, Task<BotEngineWorker>>[] array;
		lock (_gate)
		{
			array = _workers.ToArray();
			_workers.Clear();
		}
		KeyValuePair<uint, Task<BotEngineWorker>>[] array2 = array;
		for (int i = 0; i < array2.Length; i++)
		{
			KeyValuePair<uint, Task<BotEngineWorker>> keyValuePair = array2[i];
			await StopWorkerAsync(keyValuePair.Key, keyValuePair.Value, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		}
	}

	public async ValueTask DisposeAsync()
	{
		KeyValuePair<uint, Task<BotEngineWorker>>[] array;
		lock (_gate)
		{
			if (_disposed)
			{
				return;
			}
			_disposed = true;
			array = _workers.ToArray();
			_workers.Clear();
		}
		KeyValuePair<uint, Task<BotEngineWorker>>[] array2 = array;
		for (int i = 0; i < array2.Length; i++)
		{
			KeyValuePair<uint, Task<BotEngineWorker>> keyValuePair = array2[i];
			await StopWorkerAsync(keyValuePair.Key, keyValuePair.Value, CancellationToken.None).ConfigureAwait(continueOnCapturedContext: false);
		}
	}

	private void RemoveIfSame(uint fieldId, Task<BotEngineWorker> expected)
	{
		lock (_gate)
		{
			if (_workers.TryGetValue(fieldId, out Task<BotEngineWorker> value) && value == expected)
			{
				_workers.Remove(fieldId);
			}
		}
	}

	private static async Task StopWorkerAsync(uint fieldId, Task<BotEngineWorker> start, CancellationToken cancellationToken)
	{
		_ = 1;
		try
		{
			await (await start.ConfigureAwait(continueOnCapturedContext: false)).StopAsync(cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			Log.Info("bot-engine", "field={0} host encerrado", fieldId);
		}
		catch (Exception ex)
		{
			Log.Warn("bot-engine", "field={0} falló al encerrar host: {1}", fieldId, ex.Message);
		}
	}
}
