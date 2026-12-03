using System;

namespace RakionServer.World.Domain;

public static class CharacterProgression
{
	public static uint ApplyCombatExitPenalty(long currentExp, byte level, byte differential)
	{
		uint num = (uint)Math.Clamp(currentExp, 0L, 4294967295L);
		uint num2 = (uint)((level >> 1) + differential * 5);
		if (num2 >= num)
		{
			return 0u;
		}
		return num - num2;
	}

	public static CharacterProgressionState Project(CharacterProgressionState current, uint awardedExp, Func<byte, int> levelUpThreshold)
	{
		long num = checked(current.Exp + awardedExp);
		byte b = (byte)((current.Level == 0) ? 1 : current.Level);
		int num2 = current.LevelPoint;
		while (b < 99)
		{
			int num3 = levelUpThreshold(b);
			if (num3 <= 0 || num < num3)
			{
				break;
			}
			b++;
			num2 += 3;
		}
		return new CharacterProgressionState(num, b, (ushort)Math.Min(num2, 65535));
	}

	public static int TwoFifthsThreshold(Func<byte, int> cumulativeExp, byte level)
	{
		int num = cumulativeExp(level);
		if (num <= 0)
		{
			return 0;
		}
		int num2 = ((level > 1) ? cumulativeExp((byte)(level - 1)) : 0);
		int num3 = num2 + (num - num2) * 2 / 5;
		if (num3 <= 0)
		{
			return num;
		}
		return num3;
	}
}
