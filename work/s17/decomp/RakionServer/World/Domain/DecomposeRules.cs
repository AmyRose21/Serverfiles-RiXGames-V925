using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class DecomposeRules
{
	public static readonly string[] Materials = new string[9] { "Accessory", "Powder", "Abrasive", "Crystal", "Bone", "Skin", "Heart", "Soul", "Piece" };

	public const int MaterialCap = 9999;

	public static DecomposeReward? Pick(IReadOnlyList<DecomposeReward> rewards, double roll)
	{
		int num = 0;
		foreach (DecomposeReward reward in rewards)
		{
			num += Math.Max(0, reward.Weight);
		}
		if (num <= 0)
		{
			return null;
		}
		double num2 = roll * (double)num;
		foreach (DecomposeReward reward2 in rewards)
		{
			num2 -= (double)Math.Max(0, reward2.Weight);
			if (num2 < 0.0)
			{
				return reward2;
			}
		}
		return rewards[rewards.Count - 1];
	}

	public static int[] Add(IReadOnlyList<int> counters, DecomposeReward reward)
	{
		int[] array = new int[Materials.Length];
		for (int i = 0; i < array.Length; i++)
		{
			array[i] = Math.Min(9999, ((i < counters.Count) ? counters[i] : 0) + reward.Amounts[i]);
		}
		return array;
	}
}
