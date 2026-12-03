namespace RakionServer.World.Domain;

public sealed class PlayerCombatState
{
	private const int ImpactDelayMs = 120;

	private const int ActiveDurationMs = 330;

	private const int MinimumAttackIntervalMs = 250;

	private bool _hasAcceptedSequence;

	private uint _lastAcceptedSequence;

	private long _nextAttackAtMs;

	private PlayerAttackWindow? _pendingAttack;

	private bool _attackAnimationHeld;

	private byte _heldAttackAnimation;

	public uint ConfirmedHitSequence { get; private set; }

	public byte LastAttackAnimation => _heldAttackAnimation;

	public bool TryOpenAttack(uint sequence, long nowMs)
	{
		return TryOpenAttack(sequence, nowMs, 120, 330);
	}

	public bool TryOpenAttack(uint sequence, long nowMs, byte animationId)
	{
		if (_attackAnimationHeld && animationId == _heldAttackAnimation)
		{
			return false;
		}
		_attackAnimationHeld = true;
		_heldAttackAnimation = animationId;
		return TryOpenAttack(sequence, nowMs);
	}

	public void ReleaseAttackAnimation()
	{
		_attackAnimationHeld = false;
	}

	public bool TryOpenAttack(uint sequence, long nowMs, int impactDelayMs, int activeDurationMs)
	{
		if (!IsNewSequence(sequence))
		{
			return false;
		}
		_hasAcceptedSequence = true;
		_lastAcceptedSequence = sequence;
		if (nowMs < _nextAttackAtMs)
		{
			return false;
		}
		if (impactDelayMs < 0 || activeDurationMs <= 0)
		{
			return false;
		}
		_nextAttackAtMs = nowMs + 250;
		_pendingAttack = new PlayerAttackWindow(sequence, nowMs + impactDelayMs, nowMs + impactDelayMs + activeDurationMs);
		return true;
	}

	public bool TryGetActiveAttack(long nowMs, out PlayerAttackWindow attack)
	{
		attack = default(PlayerAttackWindow);
		PlayerAttackWindow? pendingAttack = _pendingAttack;
		if (pendingAttack.HasValue)
		{
			PlayerAttackWindow valueOrDefault = pendingAttack.GetValueOrDefault();
			if (nowMs > valueOrDefault.ClosesAtMs)
			{
				_pendingAttack = null;
				return false;
			}
			if (nowMs < valueOrDefault.OpensAtMs)
			{
				return false;
			}
			attack = valueOrDefault;
			return true;
		}
		return false;
	}

	public uint ConfirmHit(uint attackSequence)
	{
		ref PlayerAttackWindow? pendingAttack = ref _pendingAttack;
		if (!pendingAttack.HasValue || pendingAttack.GetValueOrDefault().Sequence != attackSequence)
		{
			return 0u;
		}
		_pendingAttack = null;
		return ++ConfirmedHitSequence;
	}

	public void Reset()
	{
		_hasAcceptedSequence = false;
		_lastAcceptedSequence = 0u;
		_nextAttackAtMs = 0L;
		_pendingAttack = null;
		ConfirmedHitSequence = 0u;
	}

	private bool IsNewSequence(uint sequence)
	{
		if (_hasAcceptedSequence)
		{
			return (int)(sequence - _lastAcceptedSequence) > 0;
		}
		return true;
	}
}
