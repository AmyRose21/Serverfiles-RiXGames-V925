using System;

namespace RakionServer.World.Domain;

public static class RandomEnchantRules
{
	private static readonly int[] DeltaWeights = new int[7] { 5, 10, 20, 30, 20, 10, 5 };

	public static int Roll(int itemId, int current, byte maxEnchant, double roll)
	{
		bool num = RecordLevel925.IsCreature(itemId);
		int num2 = (num ? 1 : 0);
		int val = (num ? Math.Min((int)maxEnchant, 99) : Math.Max(current, maxEnchant));
		return Math.Clamp(current + Delta(roll), num2, Math.Max(num2, val));
	}

	private static int Delta(double roll)
	{
		double num = Math.Clamp(roll, 0.0, 0.999999) * 100.0;
		for (int i = 0; i < DeltaWeights.Length; i++)
		{
			num -= (double)DeltaWeights[i];
			if (num < 0.0)
			{
				return i - DeltaWeights.Length / 2;
			}
		}
		return DeltaWeights.Length / 2;
	}
}
