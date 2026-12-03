using System;

namespace RakionServer.World.Domain;

public static class GoldBagRules
{
	public static int? FixedGold(int itemId)
	{
		return itemId switch
		{
			10076 => 10000, 
			10100 => 10000, 
			10197 => 1000, 
			10198 => 3000, 
			10199 => 5000, 
			10200 => 10000, 
			10201 => 30000, 
			_ => null, 
		};
	}

	public static (int Min, int Max)? RandomRange(int itemId)
	{
		switch (itemId)
		{
		case 10073:
		case 10074:
		case 10075:
			return (1000, 10000);
		case 10078:
			return (1000, 1000000);
		default:
			return null;
		}
	}

	public static bool IsBag(int itemId)
	{
		if (!FixedGold(itemId).HasValue)
		{
			return RandomRange(itemId).HasValue;
		}
		return true;
	}

	public static int Roll(int itemId, Func<double> unit)
	{
		int? num = FixedGold(itemId);
		if (num.HasValue)
		{
			return num.GetValueOrDefault();
		}
		(int Min, int Max) obj = RandomRange(itemId) ?? throw new ArgumentOutOfRangeException("itemId");
		int item = obj.Min;
		int item2 = obj.Max;
		double num2 = unit();
		int num3 = (item2 - item) / 50;
		int num4 = Math.Min(num3, (int)((double)(num3 + 1) * num2 * num2 * num2));
		return item + num4 * 50;
	}
}
