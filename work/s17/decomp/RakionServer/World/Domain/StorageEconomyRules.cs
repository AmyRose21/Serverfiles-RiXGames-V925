using System;
using RakionServer.World.Database;

namespace RakionServer.World.Domain;

public static class StorageEconomyRules
{
	public static int? PurchasePrice(ItemDef? item, bool payGold)
	{
		if (item == null)
		{
			return null;
		}
		int num = (payGold ? 1 : 2);
		int num2 = (payGold ? item.Gold : item.Cash);
		if (item.Shop != num || num2 <= 0)
		{
			return null;
		}
		return num2;
	}

	public static int SellPrice(ItemDef? item, int itemId)
	{
		if (item == null || IsPotion(itemId))
		{
			return 0;
		}
		return (int)Math.Round(item.Shop switch
		{
			1 => (double)item.Gold * 0.4, 
			2 => (double)item.Cash * 1.5, 
			_ => 0.0, 
		}, MidpointRounding.AwayFromZero);
	}

	public static bool IsPotion(int itemId)
	{
		if (itemId >= 12000)
		{
			return itemId <= 12999;
		}
		return false;
	}

	public static byte PurchaseSerialType(bool payGold)
	{
		if (!payGold)
		{
			return 2;
		}
		return 1;
	}
}
