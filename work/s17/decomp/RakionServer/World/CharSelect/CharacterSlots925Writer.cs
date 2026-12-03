using System;
using System.IO;
using System.Linq;

namespace RakionServer.World.CharSelect;

public static class CharacterSlots925Writer
{
	public const ushort Opcode = 752;

	public const uint Magic = 892483923u;

	public const int RecordSize = 8;

	public static byte[] Build(CharList list)
	{
		CharList list2 = list;
		byte slotCount = list2.SlotCount;
		bool flag = ((slotCount < 1 || slotCount > 6) ? true : false);
		if (flag || list2.Chars.Count > list2.SlotCount || list2.Chars.Any(delegate(CharSummary c)
		{
			bool flag2 = c.CharacterId <= 0 || c.Slot >= list2.SlotCount;
			if (!flag2)
			{
				byte potionSlots = c.PotionSlots;
				bool flag3 = ((potionSlots < 3 || potionSlots > 6) ? true : false);
				flag2 = flag3;
			}
			return flag2;
		}) || list2.Chars.Select((CharSummary c) => c.Slot).Distinct().Count() != list2.Chars.Count || list2.Chars.Select((CharSummary c) => c.CharacterId).Distinct().Count() != list2.Chars.Count)
		{
			throw new ArgumentException("Contadores de personaje fuera de los límites de v925.");
		}
		using MemoryStream memoryStream = new MemoryStream();
		using BinaryWriter binaryWriter = new BinaryWriter(memoryStream);
		binaryWriter.Write((ushort)752);
		binaryWriter.Write(892483923u);
		binaryWriter.Write((byte)1);
		binaryWriter.Write((byte)list2.Chars.Count);
		binaryWriter.Write((ushort)(8 + list2.Chars.Count * 8));
		foreach (CharSummary item in list2.Chars.OrderBy((CharSummary c) => c.Slot))
		{
			binaryWriter.Write(item.CharacterId);
			binaryWriter.Write(item.Slot);
			binaryWriter.Write(item.PotionSlots);
			binaryWriter.Write((ushort)0);
		}
		return memoryStream.ToArray();
	}
}
