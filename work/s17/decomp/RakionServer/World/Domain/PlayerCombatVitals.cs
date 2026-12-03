using System;

namespace RakionServer.World.Domain;

public sealed class PlayerCombatVitals
{
	public int MaxHp { get; private set; }

	public int MaxAp { get; private set; }

	public int Hp { get; private set; }

	public int Ap { get; private set; }

	public long RespawnAtMs { get; private set; }

	public byte LastDamageSourceSeat { get; private set; } = 20;


	public bool Initialized => MaxHp > 0;

	public bool Alive
	{
		get
		{
			if (Initialized)
			{
				return Hp > 0;
			}
			return false;
		}
	}

	public void Initialize(int maxHp, int maxAp)
	{
		if (maxHp <= 0 || maxAp < 0)
		{
			throw new ArgumentOutOfRangeException("maxHp");
		}
		MaxHp = maxHp;
		MaxAp = maxAp;
		Hp = maxHp;
		Ap = maxAp;
		RespawnAtMs = 0L;
		LastDamageSourceSeat = 20;
	}

	public PlayerDamageResult ApplyDamage(int damage, byte sourceSeat)
	{
		if (!Alive || damage <= 0 || sourceSeat >= 20)
		{
			return default(PlayerDamageResult);
		}
		LastDamageSourceSeat = sourceSeat;
		int num = Math.Min(Ap, damage);
		Ap -= num;
		Hp = Math.Max(0, Hp - (damage - num));
		return new PlayerDamageResult(damage, Hp, Ap, Hp == 0);
	}

	public bool Heal(int amount)
	{
		if (!Alive || amount <= 0 || Hp == MaxHp)
		{
			return false;
		}
		Hp = Math.Min(MaxHp, Hp + amount);
		return true;
	}

	public void ScheduleRespawn(long nowMs, int delayMs)
	{
		RespawnAtMs = ((!Alive && delayMs > 0) ? (nowMs + delayMs) : 0);
	}

	public bool TryRespawn(long nowMs)
	{
		if (Alive || RespawnAtMs == 0L || nowMs < RespawnAtMs)
		{
			return false;
		}
		Hp = MaxHp;
		Ap = MaxAp;
		RespawnAtMs = 0L;
		return true;
	}

	public void Reset()
	{
		MaxHp = 0;
		MaxAp = 0;
		Hp = 0;
		Ap = 0;
		RespawnAtMs = 0L;
		LastDamageSourceSeat = 20;
	}
}
