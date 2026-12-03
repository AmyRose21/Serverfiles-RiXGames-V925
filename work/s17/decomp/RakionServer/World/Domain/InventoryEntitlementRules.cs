using System;
using RakionServer.World.Database;

namespace RakionServer.World.Domain;

public static class InventoryEntitlementRules
{
	public const int StageLevelFreeProduct = 10014;

	public const long StageLevelFreeCooldownMinutes = 1440L;

	public const int StageRankClearBaseProduct = 10011;

	public static int Price(InventoryEntitlement entitlement)
	{
		return entitlement switch
		{
			InventoryEntitlement.Bag => 8000, 
			InventoryEntitlement.CharacterSlot => 12000, 
			_ => throw new ArgumentOutOfRangeException("entitlement"), 
		};
	}

	public static int ProductId(InventoryEntitlement entitlement)
	{
		return entitlement switch
		{
			InventoryEntitlement.Bag => 10006, 
			InventoryEntitlement.CharacterSlot => 10007, 
			_ => throw new ArgumentOutOfRangeException("entitlement"), 
		};
	}

	public static byte Maximum(InventoryEntitlement entitlement)
	{
		return entitlement switch
		{
			InventoryEntitlement.Bag => 3, 
			InventoryEntitlement.CharacterSlot => CharacterSlotPolicy.MaximumSlots, 
			_ => throw new ArgumentOutOfRangeException("entitlement"), 
		};
	}

	public static int PotionSlotProduct(byte currentSlots)
	{
		return currentSlots switch
		{
			3 => 10008, 
			4 => 10009, 
			5 => 10010, 
			_ => 0, 
		};
	}

	public static bool IsPotionCellUnlocked(int cell, byte potionSlots)
	{
		if (cell >= 17)
		{
			return cell < 17 + Math.Min(potionSlots, (byte)6);
		}
		return false;
	}

	public static int StageRankClearProduct(byte level)
	{
		if (level <= 20)
		{
			if (level >= 1)
			{
				return 10011;
			}
			return 0;
		}
		if (level <= 40)
		{
			return 10012;
		}
		return 10013;
	}

	public static bool CanPurchaseStageLevelFree(long currentMarker, long nowMarker)
	{
		return currentMarker <= nowMarker - 1440 - 1;
	}
}
