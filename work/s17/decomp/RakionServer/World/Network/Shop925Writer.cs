using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class Shop925Writer
{
	public static class UseItemStatus
	{
		public const byte Success = 0;

		public const byte Unusable = 1;

		public const byte QuestOngoing = 2;

		public const byte InventoryFull = 3;

		public const byte DbError = 4;

		public const byte StatExtensionApplied = 6;

		public const byte NotEnoughLevel = 15;
	}

	public readonly record struct StorageRecord(ushort ItemId, byte Slot, byte Level, uint Count, uint Expiry = 0u, uint PeriodStart = 0u, bool Posted = false, ushort Appearance = 0, ushort[]? Sockets = null, ItemGrade? Grade = null, uint Serial = 0u, uint DyeColor = 0u);

	public static byte[] MoveResult(byte status, byte sourceType, byte sourceSlot, byte sourceLevel, byte destinationType, byte destinationSlot, byte destinationLevel)
	{
		if (sourceType > 1 || destinationType > 1 || sourceSlot >= ((sourceType == 0) ? 150 : 23) || destinationSlot >= ((destinationType == 0) ? 150 : 23))
		{
			throw new ArgumentException("Casillas v925 no válidas.");
		}
		return new byte[9] { 49, 0, status, sourceType, sourceSlot, sourceLevel, destinationType, destinationSlot, destinationLevel };
	}

	public static bool TryLegacySlot(byte type, byte wireSlot, out byte slot)
	{
		slot = wireSlot;
		if (type > 1)
		{
			return false;
		}
		if (type != 0)
		{
			return wireSlot < 23;
		}
		return wireSlot < 120;
	}

	public static byte WireSlot(byte type, byte slot)
	{
		return slot;
	}

	public static byte[] PurchaseResult(byte status, ushort itemId)
	{
		byte[] obj = new byte[5] { 46, 0, status, 0, 0 };
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(3), itemId);
		return obj;
	}

	public static byte[] SaleResult(byte status, uint credit, byte slot)
	{
		byte[] obj = new byte[8] { 47, 0, status, 0, 0, 0, 0, slot };
		BinaryPrimitives.WriteUInt32LittleEndian(obj.AsSpan(3), credit);
		return obj;
	}

	public static byte[] UseItemResult(byte status)
	{
		return new byte[3] { 214, 0, status };
	}

	public static byte[] StatAllocationResult(byte status, byte statIndex, ushort statValue, ushort levelPoints, ushort powerPoints, ushort statBuff = 0)
	{
		byte[] obj = new byte[12]
		{
			51, 0, status, statIndex, 0, 0, 0, 0, 0, 0,
			0, 0
		};
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(4), statValue);
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(6), levelPoints);
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(8), powerPoints);
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(10), statBuff);
		return obj;
	}

	public static byte[] StorageCellCleared(byte cell)
	{
		if (cell >= 150)
		{
			throw new ArgumentOutOfRangeException("cell");
		}
		return new byte[5] { 226, 0, cell, 0, 0 };
	}

	public static byte[] StatAllocationLimit(ushort limit, uint expiry)
	{
		byte[] obj = new byte[8] { 235, 0, 0, 0, 0, 0, 0, 0 };
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(2), limit);
		BinaryPrimitives.WriteUInt32LittleEndian(obj.AsSpan(4), expiry);
		return obj;
	}

	public static byte[] StorageSnapshot(IReadOnlyList<(ushort ItemId, byte Slot, byte Level, uint Count)> items)
	{
		List<StorageRecord> list = new List<StorageRecord>(items.Count);
		foreach (var item in items)
		{
			list.Add(new StorageRecord(item.ItemId, item.Slot, item.Level, item.Count, 0u, 0u, Posted: false, 0));
		}
		return StorageSnapshot(list);
	}

	public static byte[] StorageSnapshot(IReadOnlyList<StorageRecord> items)
	{
		if (items.Count > 150)
		{
			throw new ArgumentOutOfRangeException("items");
		}
		List<StorageRecord> list = new List<StorageRecord>(items);
		list.Sort((StorageRecord a, StorageRecord b) => b.Slot.CompareTo(a.Slot));
		byte[] array = new byte[3 + list.Count * 57];
		array[0] = 231;
		array[2] = checked((byte)list.Count);
		HashSet<byte> hashSet = new HashSet<byte>();
		for (int i = 0; i < list.Count; i++)
		{
			StorageRecord item = list[i];
			if (item.Slot >= 150 || item.ItemId == 0 || !hashSet.Add(item.Slot))
			{
				throw new ArgumentException("Objeto o casilla no válidos.");
			}
			int num = 3 + i * 57;
			array[num] = item.Slot;
			WriteStorageRecord(array.AsSpan(num + 1, 56), item);
		}
		return array;
	}

	public static void WriteStorageRecord(Span<byte> record, StorageRecord item)
	{
		BinaryPrimitives.WriteUInt16LittleEndian(record, item.ItemId);
		record[2] = item.Level;
		ref Span<byte> reference = ref record;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(3, reference.Length - 3), item.Count);
		reference = ref record;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(7, reference.Length - 7), item.Expiry);
		if (item.Posted)
		{
			record[11] = 1;
		}
		reference = ref record;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(12, reference.Length - 12), item.Serial);
		if (item.Sockets != null)
		{
			for (int i = 0; i < item.Sockets.Length && i < 6; i++)
			{
				reference = ref record;
				int num = 16 + i * 2;
				BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(num, reference.Length - num), item.Sockets[i]);
			}
		}
		ItemGrade itemGrade = item.Grade ?? ItemGrade.Default;
		record[28] = Math.Max(itemGrade.Grade, (byte)1);
		Span<byte> span = itemGrade.Options.AsSpan(0, Math.Min(itemGrade.Options.Length, 12));
		reference = ref record;
		span.CopyTo(reference.Slice(29, reference.Length - 29));
		record[55] = itemGrade.Bless;
		reference = ref record;
		BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(45, reference.Length - 45), item.Appearance);
		reference = ref record;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(47, reference.Length - 47), item.DyeColor);
		if (item.Expiry != 0)
		{
			reference = ref record;
			BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(51, reference.Length - 51), item.PeriodStart);
		}
	}
}
