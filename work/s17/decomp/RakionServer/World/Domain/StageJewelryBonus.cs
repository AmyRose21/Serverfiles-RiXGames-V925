using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class StageJewelryBonus
{
	public readonly record struct Percent(int Exp, int Gold);

	public const int GrowthNecklace = 19055;

	public const int RichRing = 19546;

	public const int GrowthNecklaceExpPercent = 50;

	public const int RichRingGoldPercent = 50;

	public static Percent FromEquipped(IEnumerable<int> itemIds)
	{
		int num = 0;
		int num2 = 0;
		using (IEnumerator<int> enumerator = itemIds.GetEnumerator())
		{
			while (enumerator.MoveNext())
			{
				switch (enumerator.Current)
				{
				case 19055:
					num += 50;
					break;
				case 19546:
					num2 += 50;
					break;
				}
			}
		}
		return new Percent(num, num2);
	}

	public static uint Apply(uint baseValue, double powerUserMultiplier, int jewelryPercent)
	{
		double num = Math.Max(0.0, powerUserMultiplier) + (double)Math.Max(0, jewelryPercent) / 100.0;
		return checked((uint)Math.Floor((double)baseValue * num + 1E-09));
	}
}
