using System;
using System.Security.Cryptography;

namespace RakionServer.World.Domain;

public static class CharacterEconomyRules
{
	public readonly record struct CouponQuote(int FinalCost, int LoggedDiscount);

	private static readonly int[] CommonThresholds = new int[6] { 1000, 4000, 40000, 72000, 102667, 153333 };

	private static readonly int[] RareThresholds = new int[6] { 230, 857, 8571, 15429, 22000, 32857 };

	public static int StateClearCost(int level)
	{
		if (level >= 16)
		{
			if (level >= 41)
			{
				return 19000;
			}
			return 12000;
		}
		return 7000;
	}

	public static int StateClearProduct(int level)
	{
		if (level >= 16)
		{
			if (level >= 41)
			{
				return 10004;
			}
			return 10003;
		}
		return 10002;
	}

	public static int PowerUserProduct(byte mode)
	{
		return mode switch
		{
			0 => 10000, 
			1 => 10001, 
			_ => 0, 
		};
	}

	public static CouponQuote ApplyCoupon(int baseCost, int discountRate)
	{
		if (baseCost < 0)
		{
			throw new ArgumentOutOfRangeException("baseCost");
		}
		if ((discountRate < 0 || discountRate > 100) ? true : false)
		{
			throw new ArgumentOutOfRangeException("discountRate");
		}
		int num = baseCost * discountRate / 100;
		int finalCost = (baseCost - num) / 100 * 100;
		int loggedDiscount = (num + 99) / 100 * 100;
		return new CouponQuote(finalCost, loggedDiscount);
	}

	public static int LegacyPresentRoll(int legacyRandom)
	{
		checked
		{
			return (int)unchecked(checked((unchecked((long)legacyRandom) + 1L) * (legacyRandom + 1)) % 1000000);
		}
	}

	public static int? SelectPresent(int cashCost, byte characterClass, int roll, int variant)
	{
		bool flag = cashCost <= 0 || characterClass > 5;
		if (!flag)
		{
			bool flag2 = ((roll < 0 || roll >= 1000000) ? true : false);
			flag = flag2;
		}
		bool flag3 = flag;
		if (!flag3)
		{
			bool flag2 = ((variant < 0 || variant > 3) ? true : false);
			flag3 = flag2;
		}
		if (flag3)
		{
			return null;
		}
		int num = Math.Min(5, (cashCost - 1) / 5000);
		int num2 = -1;
		if (roll < CommonThresholds[num])
		{
			num2 = 1;
		}
		if (roll < RareThresholds[num])
		{
			num2 = 0;
		}
		if (num2 < 0)
		{
			return null;
		}
		return (characterClass + 1) * 1000 + ((num2 == 0) ? 240 : 40) + variant;
	}

	public static int? RollPresent(int cashCost, byte characterClass)
	{
		int roll = LegacyPresentRoll(RandomNumberGenerator.GetInt32(32768));
		int @int = RandomNumberGenerator.GetInt32(4);
		return SelectPresent(cashCost, characterClass, roll, @int);
	}
}
