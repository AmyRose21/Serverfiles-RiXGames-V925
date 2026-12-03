using RakionServer.World.Database;

namespace RakionServer.World.Domain;

public static class EquipmentRules
{
	public const byte ActiveSlotCount = 23;

	public const byte GearSlotCount = 7;

	public const byte CharacterClassCount = 6;

	public const byte DualistClass = 5;

	public const byte LastGearType = 5;

	public const byte NecklaceType = 6;

	public const byte RingType = 7;

	public const byte PetType = 8;

	public const byte PetSlotFirst = 14;

	public const byte PetSlotLast = 16;

	public const byte PotionType = 12;

	public const byte PotionSlotFirst = 17;

	public const byte PotionSlotLast = 22;

	public static bool IsActiveSlotEntitled(byte slot, byte potionSlots)
	{
		if (slot >= 17)
		{
			return InventoryEntitlementRules.IsPotionCellUnlocked(slot, potionSlots);
		}
		return true;
	}

	public static bool CanPlace(ItemDef item, byte slot, byte characterClass, byte characterLevel)
	{
		return CanPlace(item, slot, new EquipCharacter(characterClass, characterLevel, 0));
	}

	public static bool CanPlace(ItemDef item, byte slot, EquipCharacter character)
	{
		if (character.Class >= 6 || (item.Class & (1 << (int)character.Class)) == 0)
		{
			return false;
		}
		if (character.Advance < item.ComposeGroup)
		{
			return false;
		}
		if (character.Advance <= 0 && (!character.NoLevelLimit || item.ComposeGroup != 0) && character.Level < item.Level)
		{
			return false;
		}
		return CanOccupySlot(item, slot);
	}

	public static bool CanOccupySlot(ItemDef item, byte slot)
	{
		if (slot >= 23)
		{
			return false;
		}
		if (item.Type <= 5)
		{
			return slot == item.Type;
		}
		if (item.Type == 6)
		{
			return slot == 6;
		}
		return item.Type switch
		{
			7 => slot >= 7 && slot <= 9, 
			8 => slot >= 14 && slot <= 16, 
			12 => slot >= 17 && slot <= 22, 
			17 => slot == 10, 
			19 => slot == 11, 
			20 => slot == 12, 
			21 => slot == 13, 
			_ => false, 
		};
	}

	public static bool TryCanonicalActiveSlot(ItemDef item, out byte slot)
	{
		if (item.Type <= 6)
		{
			slot = item.Type;
			return true;
		}
		switch (item.Type)
		{
		case 8:
			slot = 14;
			return true;
		case 12:
			slot = 17;
			return true;
		case 17:
			slot = 10;
			return true;
		case 19:
			slot = 11;
			return true;
		case 20:
			slot = 12;
			return true;
		case 21:
			slot = 13;
			return true;
		default:
			slot = 0;
			return false;
		}
	}

	public static bool IsGearSlot(byte slot)
	{
		return slot < 7;
	}

	public static byte CharacterGender(byte characterClass)
	{
		if ((characterClass != 1 && (uint)(characterClass - 4) > 1u) || 1 == 0)
		{
			return 1;
		}
		return 2;
	}

	public static bool CanDisplay(ItemDef item, byte slot)
	{
		if (slot < 7)
		{
			return item.Type <= 6;
		}
		return false;
	}
}
