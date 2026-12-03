using System;

namespace RakionServer.World.Domain;

public static class BotCombat
{
	public const float MeleeRange = 3.25f;

	private const float MaximumVerticalDistance = 2f;

	private const float FrontalDotThreshold = 0.258819f;

	public static bool TryResolveHumanAttack(Field field, PlayerRec attacker, long nowMs, int damage, out BotCombatHit hit)
	{
		hit = default(BotCombatHit);
		if (!field.IsCombatActive(nowMs) || !CanAttack(attacker, damage) || !attacker.Combat.TryGetActiveAttack(nowMs, out var attack))
		{
			return false;
		}
		PlayerRec playerRec = FindNearestTarget(field, attacker);
		if (playerRec?.Bot == null)
		{
			return false;
		}
		uint num = attacker.Combat.ConfirmHit(attack.Sequence);
		if (num == 0)
		{
			return false;
		}
		bool died = playerRec.Bot.TakeDamage(damage, (byte)attacker.Slot, num);
		hit = new BotCombatHit(playerRec, num, died);
		return true;
	}

	public static bool TryResolveBotAttack(Field field, PlayerRec attacker, long nowMs, int damage, out BotHumanCombatHit hit)
	{
		hit = default(BotHumanCombatHit);
		BotPlayer bot = attacker.Bot;
		if (!field.IsCombatActive(nowMs) || !CanBotAttack(attacker, bot, damage) || !bot.Combat.TryGetActiveAttack(nowMs, out var attack))
		{
			return false;
		}
		PlayerRec playerRec = field.RecAt(bot.TargetSeat);
		if (!IsValidHumanTarget(attacker, playerRec) || !IsInsideHitbox(attacker, playerRec))
		{
			return false;
		}
		uint num = bot.Combat.ConfirmHit(attack.Sequence);
		if (num == 0)
		{
			return false;
		}
		PlayerDamageResult damage2 = playerRec.Vitals.ApplyDamage(damage, (byte)attacker.Slot);
		hit = new BotHumanCombatHit(playerRec, num, damage2);
		return true;
	}

	private static bool CanAttack(PlayerRec attacker, int damage)
	{
		if (attacker.Playing && !attacker.Dead && attacker.Bot == null)
		{
			return damage > 0;
		}
		return false;
	}

	private static bool CanBotAttack(PlayerRec attacker, BotPlayer? bot, int damage)
	{
		if (attacker.Playing && !attacker.Dead && bot != null && bot.EngineAttached && bot.Alive && bot.HitReactionUntilMs == 0L)
		{
			return damage > 0;
		}
		return false;
	}

	private static PlayerRec? FindNearestTarget(Field field, PlayerRec attacker)
	{
		PlayerRec result = null;
		float num = float.MaxValue;
		foreach (PlayerRec botSlot in field.BotSlots)
		{
			BotPlayer bot = botSlot.Bot;
			float num2 = MathF.Abs(botSlot.Position.Y - attacker.Position.Y);
			float num3 = botSlot.Position.HorizontalDistanceTo(attacker.Position);
			if (bot.EngineAttached && bot.Alive && botSlot.Playing && !botSlot.Dead && botSlot.Team != attacker.Team && !(num2 > 2f) && !(num3 > 3.25f) && !(num3 >= num) && IsInsideFrontalCone(attacker, botSlot.Position, num3))
			{
				result = botSlot;
				num = num3;
			}
		}
		return result;
	}

	private static bool IsInsideFrontalCone(PlayerRec attacker, BotVector targetPosition, float distance)
	{
		if (distance <= 0.01f)
		{
			return true;
		}
		float num = (targetPosition.X - attacker.Position.X) / distance;
		float num2 = (targetPosition.Z - attacker.Position.Z) / distance;
		return MathF.Sin(attacker.Heading) * num + MathF.Cos(attacker.Heading) * num2 >= 0.258819f;
	}

	private static bool IsValidHumanTarget(PlayerRec attacker, PlayerRec? target)
	{
		if (target != null && target.Bot == null && target.Playing && !target.Dead && target.Team != attacker.Team)
		{
			return target.Vitals.Alive;
		}
		return false;
	}

	private static bool IsInsideHitbox(PlayerRec attacker, PlayerRec target)
	{
		float num = MathF.Abs(target.Position.Y - attacker.Position.Y);
		float num2 = target.Position.HorizontalDistanceTo(attacker.Position);
		if (num <= 2f && num2 <= 3.25f)
		{
			return IsInsideFrontalCone(attacker, target.Position, num2);
		}
		return false;
	}
}
