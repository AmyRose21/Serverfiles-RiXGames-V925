using System;
using System.Security.Cryptography;

namespace RakionServer.World.Domain;

public static class RCashBagRules
{
	public const int FailureGoldMin = 1000;

	public const int FailureGoldMax = 10000;

	public const int Step = 50;

	public static (int Min, int Max)? Range(int itemId)
	{
		return itemId switch
		{
			10119 => (50, 10000), 
			10120 => (50, 10000), 
			10121 => (50, 100000), 
			10224 => (50, 1000), 
			_ => null, 
		};
	}

	public static bool IsBag(int itemId)
	{
		return Range(itemId).HasValue;
	}

	public static RCashReward Roll(int itemId, Func<double> unit)
	{
		(int Min, int Max) obj = Range(itemId) ?? throw new ArgumentOutOfRangeException("itemId");
		int item = obj.Min;
		int item2 = obj.Max;
		double num = 0.4 + unit() * 0.2;
		if (unit() < num)
		{
			return new RCashReward(0, Rounded(1000, 10000, unit()));
		}
		double num2 = unit();
		return new RCashReward(Rounded(item, item2, num2 * num2 * num2), 0);
	}

	private static int Rounded(int min, int max, double fraction)
	{
		int num = (max - min) / 50;
		int num2 = Math.Min(num, (int)((double)(num + 1) * fraction));
		return min + num2 * 50;
	}

	public static double SecureUnit()
	{
		return (double)RandomNumberGenerator.GetInt32(int.MaxValue) / 2147483647.0;
	}
}
