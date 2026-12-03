using System.Collections.Concurrent;
using System.Collections.Generic;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.BotEngine;

internal sealed class BotEntityTracker
{
	private enum BotEntityActivity : byte
	{
		Paused,
		Idle,
		Moving,
		Attacking,
		HitReaction,
		Dead
	}

	private readonly record struct BotEntityTraceState(MatchPhase Phase, BotEntityActivity Activity, BotControls Controls, byte TargetSeat, bool NativeReady, bool NativeAlive, bool DomainAlive, int Health)
	{
		public static BotEntityTraceState Capture(Field field, BotPlayer bot, BotEnginePlayerSnapshot snapshot)
		{
			return new BotEntityTraceState(field.Phase, ResolveActivity(field, bot), bot.EngineControls, bot.TargetSeat, snapshot.Ready, snapshot.Alive, bot.Alive, bot.Health);
		}

		private static BotEntityActivity ResolveActivity(Field field, BotPlayer bot)
		{
			if (field.State != 2 || field.Phase != MatchPhase.Playing)
			{
				return BotEntityActivity.Paused;
			}
			if (!bot.Alive)
			{
				return BotEntityActivity.Dead;
			}
			if (bot.HitReactionUntilMs != 0L)
			{
				return BotEntityActivity.HitReaction;
			}
			if (bot.EngineAttacking)
			{
				return BotEntityActivity.Attacking;
			}
			if (bot.EngineControls == BotControls.None)
			{
				return BotEntityActivity.Idle;
			}
			return BotEntityActivity.Moving;
		}
	}

	private readonly record struct BotEntityTransition(byte Seat, BotEntityTraceState State, BotVector Position, float Heading);

	private readonly ConcurrentDictionary<byte, BotEntityTraceState> _states = new ConcurrentDictionary<byte, BotEntityTraceState>();

	public void Trace(Field field, IEnumerable<byte> seats, IReadOnlyDictionary<byte, BotEnginePlayerSnapshot> snapshots)
	{
		foreach (BotEntityTransition item in CaptureTransitions(field, seats, snapshots))
		{
			Write(field.Id, item);
		}
	}

	private List<BotEntityTransition> CaptureTransitions(Field field, IEnumerable<byte> seats, IReadOnlyDictionary<byte, BotEnginePlayerSnapshot> snapshots)
	{
		List<BotEntityTransition> list = new List<BotEntityTransition>();
		lock (field.SyncRoot)
		{
			foreach (byte seat in seats)
			{
				BotPlayer botPlayer = field.RecAt(seat)?.Bot;
				if (botPlayer != null)
				{
					snapshots.TryGetValue(seat, out var value);
					BotEntityTraceState botEntityTraceState = BotEntityTraceState.Capture(field, botPlayer, value);
					if (!_states.TryGetValue(seat, out var value2) || !(value2 == botEntityTraceState))
					{
						_states[seat] = botEntityTraceState;
						list.Add(new BotEntityTransition(seat, botEntityTraceState, botPlayer.Position, botPlayer.Heading));
					}
				}
			}
			return list;
		}
	}

	private static void Write(int fieldId, BotEntityTransition transition)
	{
		BotEntityTraceState state = transition.State;
		Log.Info("bot-entity", "field={0} bot={1} phase={2} activity={3} controls={4} target={5} nativeReady={6} nativeAlive={7} domainAlive={8} hp={9} pos=({10:F2},{11:F2},{12:F2}) heading={13:F3}", fieldId, transition.Seat, state.Phase, state.Activity, state.Controls, state.TargetSeat, state.NativeReady, state.NativeAlive, state.DomainAlive, state.Health, transition.Position.X, transition.Position.Y, transition.Position.Z, transition.Heading);
	}
}
