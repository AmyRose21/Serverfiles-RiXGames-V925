using System;

namespace RakionServer.World.Domain;

public sealed class BotPlayer
{
	public const int DamageReactionMs = 1800;

	public BotVector Position;

	public BotVector Velocity;

	public float Heading;

	public bool Alive = true;

	public byte TargetSeat = 20;

	public uint MoveSeq;

	private uint _attackSequence;

	public long NextAttackReadyMs;

	public long HitReactionUntilMs;

	private byte _attackVariant;

	private bool _isMoving;

	private bool _staggerToggle;

	private BotControls _lastPublishedControls;

	private bool _lastPublishedAttack;

	private readonly BotAttackPresentation _attackPresentation = new BotAttackPresentation();

	private byte _engineAimTargetSeat = 20;

	private BotVector _lastEngineAimTarget;

	public string Name { get; init; } = "";


	public byte Level { get; init; } = 1;


	public byte CharClass { get; init; } = 1;


	public byte Team { get; init; }

	public byte Seat { get; set; } = 20;


	public BotDifficulty Difficulty { get; init; } = BotDifficulty.Normal;


	public BotProfile Profile { get; init; } = BotProfile.Normal;


	public uint LifecycleSequence { get; private set; }

	public uint DamageSequence { get; private set; }

	public byte LastAttackerSeat { get; private set; } = 20;


	public uint LastAttackerHitSequence { get; private set; }

	public PlayerCombatState Combat { get; } = new PlayerCombatState();


	public int MaxHealth { get; private set; } = 100;


	public int Health { get; private set; } = 100;


	public long RespawnAtMs { get; private set; }

	public bool IsMoving => _isMoving;

	public bool EngineAttached { get; private set; }

	public BotControls EngineControls { get; private set; }

	public bool EngineAttacking { get; private set; }

	public long FearUntilMs { get; private set; }

	public long SlowUntilMs { get; private set; }

	public void InitHealth(byte level)
	{
		MaxHealth = 100 + level * 10;
		Health = MaxHealth;
		Alive = true;
		RespawnAtMs = 0L;
		LifecycleSequence++;
	}

	public bool TakeDamage(int amount, byte attackerSeat = 20, uint attackerHitSequence = 0u)
	{
		if (!Alive || amount <= 0)
		{
			return false;
		}
		DamageSequence++;
		LastAttackerSeat = attackerSeat;
		LastAttackerHitSequence = attackerHitSequence;
		Health -= amount;
		if (Health > 0)
		{
			return false;
		}
		Health = 0;
		Alive = false;
		LifecycleSequence++;
		return true;
	}

	public BotDamageReaction NextDamageReaction(bool died)
	{
		if (died)
		{
			return BotDamageReaction.Knockdown;
		}
		_staggerToggle = !_staggerToggle;
		if (!_staggerToggle)
		{
			return BotDamageReaction.StaggerB;
		}
		return BotDamageReaction.StaggerA;
	}

	public void BeginHitReaction(long nowMs)
	{
		HitReactionUntilMs = nowMs + 1800;
		Velocity = BotVector.Zero;
		_isMoving = false;
		TargetSeat = 20;
		NextAttackReadyMs = Math.Max(NextAttackReadyMs, HitReactionUntilMs);
		EngineControls = BotControls.None;
		EngineAttacking = false;
		_lastPublishedAttack = false;
		_attackPresentation.Reset();
	}

	public void ApplyFreeze(long nowMs)
	{
		HitReactionUntilMs = Math.Max(HitReactionUntilMs, nowMs + 2000);
		NextAttackReadyMs = Math.Max(NextAttackReadyMs, HitReactionUntilMs);
	}

	public void ApplyFear(long nowMs)
	{
		FearUntilMs = nowMs + 3000;
		NextAttackReadyMs = Math.Max(NextAttackReadyMs, FearUntilMs);
		TargetSeat = 20;
	}

	public bool IsFeared(long nowMs)
	{
		return nowMs < FearUntilMs;
	}

	public void ApplySlow(long nowMs)
	{
		SlowUntilMs = nowMs + 4000;
	}

	private bool IsSlowed(long nowMs)
	{
		return nowMs < SlowUntilMs;
	}

	public bool CanWalk(long nowMs)
	{
		if (IsSlowed(nowMs))
		{
			return (float)(nowMs % 1000) < 700f;
		}
		return true;
	}

	public bool TryFinishHitReaction(long nowMs)
	{
		if (HitReactionUntilMs == 0L || nowMs < HitReactionUntilMs)
		{
			return false;
		}
		HitReactionUntilMs = 0L;
		return Alive;
	}

	public BotAttackVariant NextAttackVariant()
	{
		byte result = (byte)(_attackVariant % 3);
		_attackVariant++;
		return (BotAttackVariant)result;
	}

	public bool TryStartAttack(long nowMs)
	{
		if (!Alive || nowMs < NextAttackReadyMs)
		{
			return false;
		}
		NextAttackReadyMs = nowMs + (IsSlowed(nowMs) ? ((int)((float)Profile.AttackCooldownMs / 0.7f)) : Profile.AttackCooldownMs);
		return Combat.TryOpenAttack(++_attackSequence, nowMs);
	}

	public bool ShouldPublishLocomotion(bool moving)
	{
		if (_isMoving == moving)
		{
			return false;
		}
		_isMoving = moving;
		return true;
	}

	public bool ShouldPublishControls(BotControls controls)
	{
		BotControls botControls = controls & (BotControls.W | BotControls.A | BotControls.S | BotControls.D | BotControls.Space);
		if (_lastPublishedControls == botControls)
		{
			return false;
		}
		_lastPublishedControls = botControls;
		_isMoving = (botControls & ~BotControls.Space) != 0;
		return true;
	}

	public void ObserveEngineAttack(long nowMs)
	{
		bool num = EngineAttacking && !_lastPublishedAttack;
		_lastPublishedAttack = EngineAttacking;
		if (num)
		{
			_attackPresentation.Start(CharClass, NextAttackVariant(), nowMs);
		}
	}

	public bool TryTakeAttackAnimation(long nowMs, out byte animationId)
	{
		return _attackPresentation.TryTake(nowMs, out animationId);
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
		ResetRoundState();
		return true;
	}

	public void BeginRound()
	{
		ResetRoundState();
	}

	public void RefreshLifecycle()
	{
		LifecycleSequence++;
	}

	public void ResetForLobby()
	{
		bool num = !Alive;
		Health = MaxHealth;
		Alive = true;
		Position = BotVector.Zero;
		Velocity = BotVector.Zero;
		Heading = 0f;
		TargetSeat = 20;
		MoveSeq = 0u;
		NextAttackReadyMs = 0L;
		HitReactionUntilMs = 0L;
		SlowUntilMs = 0L;
		FearUntilMs = 0L;
		RespawnAtMs = 0L;
		_attackVariant = 0;
		_attackSequence = 0u;
		Combat.Reset();
		_isMoving = false;
		_lastPublishedControls = BotControls.None;
		_lastPublishedAttack = false;
		_attackPresentation.Reset();
		LastAttackerSeat = 20;
		LastAttackerHitSequence = 0u;
		EngineControls = BotControls.None;
		EngineAttacking = false;
		if (num)
		{
			LifecycleSequence++;
		}
	}

	private void ResetRoundState()
	{
		Health = MaxHealth;
		Alive = true;
		RespawnAtMs = 0L;
		Velocity = BotVector.Zero;
		TargetSeat = 20;
		NextAttackReadyMs = 0L;
		HitReactionUntilMs = 0L;
		SlowUntilMs = 0L;
		FearUntilMs = 0L;
		_attackVariant = 0;
		_attackSequence = 0u;
		Combat.Reset();
		_isMoving = false;
		_lastPublishedControls = BotControls.None;
		_lastPublishedAttack = false;
		_attackPresentation.Reset();
		LastAttackerSeat = 20;
		LastAttackerHitSequence = 0u;
		EngineControls = BotControls.None;
		EngineAttacking = false;
		LifecycleSequence++;
	}

	public void ApplyEngineTransform(BotVector position, float heading)
	{
		Position = position;
		Heading = heading;
	}

	public void AttachEngine()
	{
		EngineAttached = true;
	}

	public void SetEngineIntent(BotControls controls, bool attacking)
	{
		EngineControls = controls;
		EngineAttacking = attacking;
	}

	public void PauseEngine()
	{
		EngineControls = BotControls.None;
		EngineAttacking = false;
		TargetSeat = 20;
		_isMoving = false;
		_lastPublishedControls = BotControls.None;
		_lastPublishedAttack = false;
		_attackPresentation.Reset();
	}

	public bool ShouldRefreshEngineAim(byte targetSeat, BotVector target)
	{
		if (_engineAimTargetSeat == targetSeat && _lastEngineAimTarget.HorizontalDistanceTo(target) <= 5f)
		{
			return false;
		}
		_engineAimTargetSeat = targetSeat;
		_lastEngineAimTarget = target;
		return true;
	}
}
