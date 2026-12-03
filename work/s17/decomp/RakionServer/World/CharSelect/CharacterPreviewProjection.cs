using System;
using System.Collections.Generic;
using RakionServer.World.Database;
using RakionServer.World.Domain;

namespace RakionServer.World.CharSelect;

public static class CharacterPreviewProjection
{
	public static CharacterPreview Build(CharacterInfo character, IReadOnlyList<UserItem> items, Func<int, ItemDef?> findDefinition)
	{
		ushort[] array = new ushort[7];
		byte[] array2 = new byte[7];
		foreach (UserItem item in items)
		{
			if (EquipmentRules.IsGearSlot(item.Slot))
			{
				ItemDef itemDef = findDefinition(item.ItemId);
				if (itemDef != null && EquipmentRules.CanDisplay(itemDef, item.Slot))
				{
					array[item.Slot] = checked((ushort)item.ItemId);
					array2[item.Slot] = item.Level;
				}
			}
		}
		return new CharacterPreview(array, array2);
	}
}
