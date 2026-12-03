using System;
using System.Buffers.Binary;
using RakionServer.World.Network;

namespace RakionServer.World.CharSelect;

public static class CharacterEquipment925Writer
{
	public const ushort Opcode = 753;

	public const uint Magic = 892483920u;

	public const int HeaderSize = 14;

	public const int BodySize = 1325;

	public static byte[] Build(CharSummary character)
	{
		if (character.CharacterId <= 0 || character.Slot >= 6)
		{
			throw new ArgumentException("Identidad de personaje no válida.");
		}
		int[] array = new int[23];
		int[] array2 = new int[23];
		int[] array3 = new int[23];
		int[] array4 = new int[23];
		EquipmentBridge925.RowDetail[] array5 = new EquipmentBridge925.RowDetail[23];
		bool[] array6 = new bool[23];
		foreach (CharacterEquipmentItem item in character.ActiveEquipment)
		{
			if (item.Slot >= 23 || array6[item.Slot] || item.ItemId == 0 || item.Count < 0)
			{
				throw new ArgumentException("Casilla repetida o equipo no válido.");
			}
			array6[item.Slot] = true;
			array[item.Slot] = item.ItemId;
			array2[item.Slot] = item.Refinement;
			array3[item.Slot] = item.Count;
			array4[item.Slot] = item.Appearance;
			array5[item.Slot] = item.Detail;
		}
		byte[] array7 = EquipmentBridge925.Build(character.CharacterId, array, array2, array3, 1, array4, array5);
		byte[] array8 = new byte[1327];
		BinaryPrimitives.WriteUInt16LittleEndian(array8, 753);
		Span<byte> destination = array8.AsSpan(2);
		BinaryPrimitives.WriteUInt32LittleEndian(destination, 892483920u);
		destination[4] = 1;
		destination[5] = character.Slot;
		destination[6] = 23;
		ref Span<byte> reference = ref destination;
		BinaryPrimitives.WriteInt32LittleEndian(reference.Slice(8, reference.Length - 8), character.CharacterId);
		reference = ref destination;
		BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(12, reference.Length - 12), 1325);
		Span<byte> span = array7.AsSpan(60);
		reference = ref destination;
		span.CopyTo(reference.Slice(14, reference.Length - 14));
		return array8;
	}
}
