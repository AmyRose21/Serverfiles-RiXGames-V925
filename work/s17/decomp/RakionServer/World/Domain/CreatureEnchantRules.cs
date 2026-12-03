using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class CreatureEnchantRules
{
	public const int Apatite = 13050;

	public const int Peridot = 13051;

	public const int Tanzanite = 13052;

	public const int Enstatite = 13053;

	public const int Diopside = 13054;

	public const int KanesBloodStain = 14011;

	public const int CreatureProtector = 14012;

	public const int Abradant = 14001;

	public static bool IsCreatureStone(int catalystId)
	{
		if (catalystId >= 13050)
		{
			return catalystId <= 13054;
		}
		return false;
	}

	public static bool TryCountJewels(IReadOnlyList<EnchantItemRef> materials, out int protectors, out int bloodStains)
	{
		protectors = (bloodStains = 0);
		foreach (EnchantItemRef material in materials)
		{
			if (material.RowId <= 0)
			{
				return false;
			}
			if (material.ItemId == 14012)
			{
				protectors++;
			}
			else if (material.ItemId == 14011)
			{
				bloodStains++;
			}
			else if (material.ItemId != 14001)
			{
				return false;
			}
		}
		return true;
	}

	public static int NewLevel(int currentLevel, bool success)
	{
		int num = Math.Max(currentLevel, 1);
		if (!success)
		{
			return num;
		}
		return Math.Min(num + 1, 99);
	}
}
