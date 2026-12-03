using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class InventorySplitPotionRules
{
	public const byte Ok = 0;

	public const byte Failed = 1;

	public const byte InventoryFull = 2;

	public static int FreeCell(IReadOnlyList<int> boxItems, int usableCells)
	{
		int num = Math.Min(boxItems.Count, usableCells);
		for (int i = 0; i < num; i++)
		{
			if (boxItems[i] == 0)
			{
				return i;
			}
		}
		return -1;
	}

	public static byte Validate(int cell, int usableCells, int itemId, int count, uint quantity, int freeCell)
	{
		if (cell < 0 || cell >= usableCells || !StorageEconomyRules.IsPotion(itemId))
		{
			return 1;
		}
		if (quantity == 0 || quantity >= (uint)Math.Max(0, count))
		{
			return 1;
		}
		if (freeCell >= 0)
		{
			return 0;
		}
		return 2;
	}
}
