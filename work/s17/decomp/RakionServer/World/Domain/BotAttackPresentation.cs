using System;

namespace RakionServer.World.Domain;

public sealed class BotAttackPresentation
{
	private const byte CapturedArcherClass = 1;

	private static readonly BotAttackAnimationStep[][] ArcherProfiles = new BotAttackAnimationStep[3][]
	{
		new BotAttackAnimationStep[3]
		{
			new BotAttackAnimationStep(25, 0),
			new BotAttackAnimationStep(24, 547),
			new BotAttackAnimationStep(12, 703)
		},
		new BotAttackAnimationStep[3]
		{
			new BotAttackAnimationStep(27, 0),
			new BotAttackAnimationStep(26, 297),
			new BotAttackAnimationStep(18, 407)
		},
		new BotAttackAnimationStep[2]
		{
			new BotAttackAnimationStep(0, 0),
			new BotAttackAnimationStep(1, 554)
		}
	};

	private static readonly BotAttackAnimationStep[][] ConservativeProfiles = new BotAttackAnimationStep[3][]
	{
		new BotAttackAnimationStep[1]
		{
			new BotAttackAnimationStep(25, 0)
		},
		new BotAttackAnimationStep[1]
		{
			new BotAttackAnimationStep(24, 0)
		},
		new BotAttackAnimationStep[1]
		{
			new BotAttackAnimationStep(12, 0)
		}
	};

	private BotAttackAnimationStep[] _steps = Array.Empty<BotAttackAnimationStep>();

	private long _startedAtMs;

	private int _nextStep;

	public void Start(byte charClass, BotAttackVariant variant, long nowMs)
	{
		BotAttackAnimationStep[][] array = ((charClass == 1) ? ArcherProfiles : ConservativeProfiles);
		_steps = array[(uint)variant];
		_startedAtMs = nowMs;
		_nextStep = 0;
	}

	public bool TryTake(long nowMs, out byte animationId)
	{
		animationId = 0;
		if (_nextStep >= _steps.Length)
		{
			return false;
		}
		BotAttackAnimationStep botAttackAnimationStep = _steps[_nextStep];
		if (nowMs - _startedAtMs < botAttackAnimationStep.OffsetMs)
		{
			return false;
		}
		animationId = botAttackAnimationStep.AnimationId;
		_nextStep++;
		return true;
	}

	public void Reset()
	{
		_steps = Array.Empty<BotAttackAnimationStep>();
		_startedAtMs = 0L;
		_nextStep = 0;
	}
}
