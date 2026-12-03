using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.BotEngine;

internal sealed class BotEngineCoordinator : IAsyncDisposable
{
	private sealed class FieldSession
	{
		public BotEngineWorker Worker { get; }

		public long LastTickMs { get; set; }

		public ConcurrentDictionary<byte, uint> BotIds { get; }

		public ConcurrentDictionary<byte, uint> LifecycleSequences { get; }

		public ConcurrentDictionary<byte, uint> DamageSequences { get; }

		public ConcurrentDictionary<byte, BotEnginePlayerSnapshot> Snapshots { get; }

		public BotEntityTracker EntityTracker { get; }

		public bool Paused { get; set; }

		public FieldSession(BotEngineWorker worker)
		{
			Worker = worker;
			BotIds = new ConcurrentDictionary<byte, uint>();
			LifecycleSequences = new ConcurrentDictionary<byte, uint>();
			DamageSequences = new ConcurrentDictionary<byte, uint>();
			Snapshots = new ConcurrentDictionary<byte, BotEnginePlayerSnapshot>();
			EntityTracker = new BotEntityTracker();
			base._002Ector();
		}
	}

	private readonly record struct LifecycleCommand(byte Seat, uint BotId, uint Sequence, BotEngineLifecycle State);

	private readonly record struct DamageReactionCommand(byte Seat, uint BotId, uint Sequence, byte AttackerSeat);

	private readonly WorldConfig.BotEngineConfig _config;

	private readonly BotEngineSupervisor _supervisor;

	private readonly ConcurrentDictionary<int, FieldSession> _sessions;

	public bool Enabled => _config.Enabled;

	public BotEngineCoordinator(WorldConfig.BotEngineConfig config)
	{
		_config = config;
		_supervisor = new BotEngineSupervisor(new BotEngineWorkerOptions(config.HostPath, config.ClientRoot, TimeSpan.FromSeconds(config.StartupTimeoutSeconds), TimeSpan.FromSeconds(config.ShutdownTimeoutSeconds)));
		_sessions = new ConcurrentDictionary<int, FieldSession>();
		base._002Ector();
	}

	public async Task WarmUpFieldAsync(Field field, CancellationToken cancellationToken)
	{
		if (!Enabled || !BattleWorldCatalog.Supports(field.MapId))
		{
			return;
		}
		try
		{
			await StartWorkerAsync(field, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		}
		catch (Exception ex)
		{
			Log.Warn("bot-engine", "field={0} pré-aquecimento falló: {1}", field.Id, ex.Message);
		}
	}

	private Task<BotEngineWorker> StartWorkerAsync(Field field, CancellationToken cancellationToken)
	{
		BotEngineFieldRequest field2 = new BotEngineFieldRequest((uint)field.Id, (ushort)_config.MaxBotsPerField, field.MapId, field.Mode, BattleWorldCatalog.Resolve(field.MapId));
		return _supervisor.StartFieldAsync(field2, cancellationToken);
	}

	public async Task AddBotAsync(Field field, byte seat, BotPlayer bot, CancellationToken cancellationToken)
	{
		if (!Enabled)
		{
			throw new InvalidOperationException("Bot Engine Host está desativado.");
		}
		BotEngineWorker worker = await StartWorkerAsync(field, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		FieldSession session = _sessions.GetOrAdd(field.Id, (int _) => new FieldSession(worker));
		if (session.Worker != worker)
		{
			throw new InvalidOperationException($"Field {field.Id} tiene worker diferente.");
		}
		checked
		{
			uint botId = unchecked((uint)seat) + 1u;
			await worker.AddBotAsync(new BotEngineBotRequest(botId, bot.Name, "Human"), cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			if (!session.BotIds.TryAdd(seat, botId))
			{
				throw new InvalidOperationException($"Seat {seat} ya tiene player nativo.");
			}
			session.LifecycleSequences[seat] = bot.LifecycleSequence;
			session.DamageSequences[seat] = bot.DamageSequence;
		}
	}

	public async Task<bool> TickFieldAsync(Field field, CancellationToken cancellationToken)
	{
		if (!_sessions.TryGetValue(field.Id, out FieldSession session))
		{
			return true;
		}
		try
		{
			if (!IsMatchPlaying(field))
			{
				await PauseFieldAsync(field, session, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
				session.EntityTracker.Trace(field, session.BotIds.Keys, session.Snapshots);
				return true;
			}
			session.Paused = false;
			await SynchronizeDamageReactionsAsync(field, session, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			await SynchronizeLifecyclesAsync(field, session, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			await session.Worker.TickAsync(ResolveFrames(session), cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			foreach (KeyValuePair<byte, uint> entry in session.BotIds)
			{
				BotEnginePlayerSnapshot botEnginePlayerSnapshot = await session.Worker.SnapshotAsync(entry.Value, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
				session.Snapshots[entry.Key] = botEnginePlayerSnapshot;
				ApplySnapshot(field, entry.Key, botEnginePlayerSnapshot);
			}
			await ApplyIntentsAsync(field, session, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			session.EntityTracker.Trace(field, session.BotIds.Keys, session.Snapshots);
			return true;
		}
		catch (Exception ex) when (!(ex is OperationCanceledException) || !cancellationToken.IsCancellationRequested)
		{
			Log.Error("bot-engine", "field={0} perdeu host nativo: {1}", field.Id, ex.Message);
			await StopFieldAsync(field.Id, CancellationToken.None).ConfigureAwait(continueOnCapturedContext: false);
			return false;
		}
	}

	public async Task StopFieldAsync(int fieldId, CancellationToken cancellationToken)
	{
		_sessions.TryRemove(fieldId, out FieldSession _);
		await _supervisor.StopFieldAsync((uint)fieldId, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
	}

	public async ValueTask DisposeAsync()
	{
		_sessions.Clear();
		await _supervisor.DisposeAsync().ConfigureAwait(continueOnCapturedContext: false);
	}

	private static uint ResolveFrames(FieldSession session)
	{
		long tickCount = Environment.TickCount64;
		long lastTickMs = session.LastTickMs;
		session.LastTickMs = tickCount;
		if (lastTickMs == 0L)
		{
			return 1u;
		}
		return (uint)Math.Clamp((tickCount - lastTickMs) / 50, 1L, 8L);
	}

	private static bool IsMatchPlaying(Field field)
	{
		lock (field.SyncRoot)
		{
			return field.IsCombatActive(Environment.TickCount64);
		}
	}

	private static async Task PauseFieldAsync(Field field, FieldSession session, CancellationToken cancellationToken)
	{
		session.LastTickMs = 0L;
		if (session.Paused)
		{
			return;
		}
		lock (field.SyncRoot)
		{
			foreach (byte key in session.BotIds.Keys)
			{
				field.RecAt(key)?.Bot?.PauseEngine();
			}
		}
		foreach (KeyValuePair<byte, uint> botId in session.BotIds)
		{
			await session.Worker.ApplyInputAsync(botId.Value, BotEngineInput.None, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		}
		session.Paused = true;
	}

	private static void ApplySnapshot(Field field, byte seat, BotEnginePlayerSnapshot snapshot)
	{
		lock (field.SyncRoot)
		{
			PlayerRec playerRec = field.RecAt(seat);
			if (playerRec?.Bot != null)
			{
				BotVector position = new BotVector(snapshot.X, snapshot.Y, snapshot.Z);
				float heading = NormalizeEngineHeading(snapshot.RotationX);
				playerRec.Bot.ApplyEngineTransform(position, heading);
				playerRec.Position = position;
				playerRec.Heading = heading;
			}
		}
	}

	private static float NormalizeEngineHeading(float engineDegrees)
	{
		float num;
		for (num = engineDegrees * (float)Math.PI / 180f + (float)Math.PI; num > (float)Math.PI; num -= (float)Math.PI * 2f)
		{
		}
		for (; num < -(float)Math.PI; num += (float)Math.PI * 2f)
		{
		}
		return num;
	}

	private static async Task ApplyIntentsAsync(Field field, FieldSession session, CancellationToken cancellationToken)
	{
		long now = Environment.TickCount64;
		foreach (KeyValuePair<byte, uint> entry in session.BotIds)
		{
			if (!BotEngineBrain.TryPlan(field, entry.Key, entry.Value, now, out var intent))
			{
				ClearIntent(field, entry.Key);
				await session.Worker.ApplyInputAsync(entry.Value, BotEngineInput.None, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
				continue;
			}
			if (ShouldRefreshAim(field, entry.Key, intent))
			{
				await session.Worker.AimAsync(intent.Aim, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			}
			await session.Worker.ApplyInputAsync(entry.Value, intent.Input, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		}
	}

	private static async Task SynchronizeLifecyclesAsync(Field field, FieldSession session, CancellationToken cancellationToken)
	{
		List<LifecycleCommand> list = CaptureLifecycleCommands(field, session);
		foreach (LifecycleCommand command in list)
		{
			await session.Worker.SetLifecycleAsync(command.BotId, command.State, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			session.LifecycleSequences[command.Seat] = command.Sequence;
		}
	}

	private static async Task SynchronizeDamageReactionsAsync(Field field, FieldSession session, CancellationToken cancellationToken)
	{
		List<DamageReactionCommand> list = CaptureDamageReactionCommands(field, session);
		foreach (DamageReactionCommand command in list)
		{
			await session.Worker.ApplyDamageReactionAsync(command.BotId, command.AttackerSeat, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			session.DamageSequences[command.Seat] = command.Sequence;
		}
	}

	private static List<LifecycleCommand> CaptureLifecycleCommands(Field field, FieldSession session)
	{
		List<LifecycleCommand> list = new List<LifecycleCommand>();
		lock (field.SyncRoot)
		{
			foreach (KeyValuePair<byte, uint> botId in session.BotIds)
			{
				BotPlayer botPlayer = field.RecAt(botId.Key)?.Bot;
				if (botPlayer != null && (!session.LifecycleSequences.TryGetValue(botId.Key, out var value) || value != botPlayer.LifecycleSequence))
				{
					list.Add(new LifecycleCommand(botId.Key, botId.Value, botPlayer.LifecycleSequence, botPlayer.Alive ? BotEngineLifecycle.Alive : BotEngineLifecycle.Dead));
				}
			}
			return list;
		}
	}

	private static List<DamageReactionCommand> CaptureDamageReactionCommands(Field field, FieldSession session)
	{
		List<DamageReactionCommand> list = new List<DamageReactionCommand>();
		lock (field.SyncRoot)
		{
			foreach (KeyValuePair<byte, uint> botId in session.BotIds)
			{
				BotPlayer botPlayer = field.RecAt(botId.Key)?.Bot;
				if (botPlayer != null && botPlayer.DamageSequence != 0 && botPlayer.LastAttackerSeat != 20 && (!session.DamageSequences.TryGetValue(botId.Key, out var value) || value != botPlayer.DamageSequence))
				{
					list.Add(new DamageReactionCommand(botId.Key, botId.Value, botPlayer.DamageSequence, botPlayer.LastAttackerSeat));
				}
			}
			return list;
		}
	}

	private static void ClearIntent(Field field, byte seat)
	{
		lock (field.SyncRoot)
		{
			field.RecAt(seat)?.Bot?.SetEngineIntent(BotControls.None, attacking: false);
		}
	}

	private static bool ShouldRefreshAim(Field field, byte seat, BotEngineIntent intent)
	{
		lock (field.SyncRoot)
		{
			PlayerRec? playerRec = field.RecAt(seat);
			return playerRec != null && (playerRec.Bot?.ShouldRefreshEngineAim(intent.TargetSeat, new BotVector(intent.Aim.X, intent.Aim.Y, intent.Aim.Z))).GetValueOrDefault();
		}
	}
}
