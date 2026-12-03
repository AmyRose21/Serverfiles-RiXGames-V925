using System;
using System.Collections.Generic;
using RakionServer.World.Database;
using RakionServer.World.Domain;
using RakionServer.World.Network;

namespace RakionServer.World.CharSelect;

public static class CharacterEquipment925Projection
{
	public static IReadOnlyList<CharacterEquipmentItem> Build(CharacterInfo character, IReadOnlyList<UserItem> items, IReadOnlyList<(int Cell, int ItemId, int Count)> potions, Func<int, ItemDef?> findDefinition)
	{
		SortedDictionary<byte, CharacterEquipmentItem> sortedDictionary = new SortedDictionary<byte, CharacterEquipmentItem>();
		foreach (UserItem item4 in items)
		{
			bool flag = item4.Slot >= 17;
			if (!flag)
			{
				int itemId = item4.ItemId;
				bool flag2 = ((itemId <= 0 || itemId > 65535) ? true : false);
				flag = flag2;
			}
			if (!flag)
			{
				ItemDef itemDef = findDefinition(item4.ItemId);
				if (itemDef != null && EquipmentRules.CanOccupySlot(itemDef, item4.Slot))
				{
					int num = AutoEnchantRules.Apply(character.Effects.IsActive(TimedEffect.AutoEnchant, StageLevelFreePolicy.CurrentMinuteMarker(DateTime.Now)), item4.Slot, itemDef, item4.Level);
					sortedDictionary.Add(item4.Slot, new CharacterEquipmentItem(item4.Slot, (ushort)item4.ItemId, (byte)num, 1, (ushort)Math.Clamp(item4.Appearance, 0, 65535), new EquipmentBridge925.RowDetail((uint)Math.Max(0, item4.LimitTime), (uint)Math.Max(0, item4.PeriodStart), item4.Posted, item4.Sockets, item4.Grade)));
				}
			}
		}
		foreach (var potion in potions)
		{
			int item = potion.Cell;
			int item2 = potion.ItemId;
			int item3 = potion.Count;
			bool flag = item < 17 || item > 22;
			if (!flag)
			{
				bool flag2 = ((item2 <= 0 || item2 > 65535) ? true : false);
				flag = flag2;
			}
			if (!flag && item3 > 0 && InventoryEntitlementRules.IsPotionCellUnlocked(item, character.PotionSlots))
			{
				ItemDef itemDef2 = findDefinition(item2);
				if (itemDef2 != null && itemDef2.Type == 12)
				{
					sortedDictionary.Add((byte)item, new CharacterEquipmentItem((byte)item, (ushort)item2, 0, item3, 0));
				}
			}
		}
		return new List<CharacterEquipmentItem>(sortedDictionary.Values);
	}
}
