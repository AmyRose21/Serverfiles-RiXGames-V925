using RakionServer.World.Domain;

namespace RakionServer.World.BotEngine;

internal static class BotEngineBrain
{
	private const float MinimumAttackDistance = 1.25f;

	private const float AttackRange = 3.25f;

	public static bool TryPlan(Field field, byte botSeat, uint botId, long now, out BotEngineIntent intent)
	{
		intent = default(BotEngineIntent);
		lock (field.SyncRoot)
		{
			if (field.State != 2 || field.Phase != MatchPhase.Playing)
			{
				return false;
			}
			PlayerRec playerRec = field.RecAt(botSeat);
			BotPlayer botPlayer = playerRec?.Bot;
			if (playerRec == null || botPlayer == null || !botPlayer.Alive)
			{
				return false;
			}
			botPlayer.TryFinishHitReaction(now);
			if (botPlayer.HitReactionUntilMs != 0L)
			{
				return false;
			}
			if (!TryFindNearestEnemy(field, playerRec, out PlayerRec target))
			{
				return false;
			}
			float distance = botPlayer.Position.HorizontalDistanceTo(target.Position);
			BotEngineInput botEngineInput = ResolveInput(botPlayer, distance, now);
			BotControls controls = ToControls(botEngineInput);
			playerRec.Heading = (botPlayer.Heading = playerRec.Position.HeadingTo(target.Position));
			botPlayer.TargetSeat = (byte)target.Slot;
			botPlayer.SetEngineIntent(controls, botEngineInput.HasFlag(BotEngineInput.PrimaryAttack));
			intent = new BotEngineIntent(new BotEngineAim(botId, target.Position.X, target.Position.Y, target.Position.Z), botEngineInput, (byte)target.Slot, controls);
			return true;
		}
	}

	private static bool TryFindNearestEnemy(Field field, PlayerRec bot, out PlayerRec target)
	{
		target = null;
		float num = float.MaxValue;
		PlayerRec[] slots = field.Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Session != null && playerRec.Participant && !playerRec.Dead && playerRec.Team != bot.Team)
			{
				float num2 = bot.Position.HorizontalDistanceTo(playerRec.Position);
				if (!(num2 >= num))
				{
					num = num2;
					target = playerRec;
				}
			}
		}
		return target != null;
	}

	private static BotEngineInput ResolveInput(BotPlayer bot, float distance, long now)
	{
		if (bot.IsFeared(now))
		{
			if (!bot.CanWalk(now))
			{
				return BotEngineInput.None;
			}
			return BotEngineInput.Backward;
		}
		if (distance > 3.25f)
		{
			if (!bot.CanWalk(now))
			{
				return BotEngineInput.None;
			}
			return BotEngineInput.Forward;
		}
		if (distance < 1.25f)
		{
			if (!bot.CanWalk(now))
			{
				return BotEngineInput.None;
			}
			return BotEngineInput.Backward;
		}
		if (!bot.TryStartAttack(now))
		{
			return BotEngineInput.None;
		}
		return BotEngineInput.PrimaryAttack;
	}

	private static BotControls ToControls(BotEngineInput input)
	{
		BotControls botControls = BotControls.None;
		if (input.HasFlag(BotEngineInput.Forward))
		{
			botControls |= BotControls.W;
		}
		if (input.HasFlag(BotEngineInput.Backward))
		{
			botControls |= BotControls.S;
		}
		if (input.HasFlag(BotEngineInput.Left))
		{
			botControls |= BotControls.A;
		}
		if (input.HasFlag(BotEngineInput.Right))
		{
			botControls |= BotControls.D;
		}
		if (input.HasFlag(BotEngineInput.Jump))
		{
			botControls |= BotControls.Space;
		}
		return botControls;
	}
}
