using System;
using System.Buffers.Binary;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class EquipmentBridge925
{
	public readonly record struct RowDetail(uint Expiry, uint PeriodStart = 0u, bool Posted = false, ushort[]? Sockets = null, ItemGrade? Grade = null, uint Serial = 0u, uint DyeColor = 0u);

	public const uint Magic = 892483922u;

	public const byte Version = 1;

	public const int Slots = 23;

	public static bool CanServe(bool authenticated, bool slotActive, int activeCharacter, int requestedCharacter, byte status, bool inventoryOpen)
	{
		return authenticated && slotActive && activeCharacter > 0 && activeCharacter == requestedCharacter && status == 2 && inventoryOpen;
	}

	public static bool CanPrefetch(bool authenticated, bool slotActive, int activeCharacter, int requestedCharacter, byte status)
	{
		return CanServe(authenticated, slotActive, activeCharacter, requestedCharacter, status, inventoryOpen: true);
	}

	public static bool TryRequest(ReadOnlySpan<byte> payload, out int characterId)
	{
		characterId = 0;
		if (payload.Length < 12 || payload.Length > 20 || BinaryPrimitives.ReadUInt32LittleEndian(payload) != 892483922 || payload[4] != 1 || (payload[5] != 1 && payload[5] != 2) || payload[6] != 23 || payload[7] != 0)
		{
			return false;
		}
		for (int i = 12; i < payload.Length; i++)
		{
			if (payload[i] != 0)
			{
				return false;
			}
		}
		characterId = BinaryPrimitives.ReadInt32LittleEndian(payload.Slice(8, payload.Length - 8));
		return characterId > 0;
	}

	public static byte[] Build(int characterId, ReadOnlySpan<int> items, ReadOnlySpan<int> levels, ReadOnlySpan<int> counts, byte operation = 1, ReadOnlySpan<int> appearances = default(ReadOnlySpan<int>), ReadOnlySpan<RowDetail> details = default(ReadOnlySpan<RowDetail>))
	{
		if (characterId <= 0 || items.Length != 23 || levels.Length != 23 || counts.Length != 23 || (appearances.Length != 0 && appearances.Length != 23) || (details.Length != 0 && details.Length != 23) || (operation != 1 && operation != 2 && operation != 3))
		{
			throw new ArgumentException("El snapshot requiere un personaje y sus 23 casillas.");
		}
		byte[] array = new byte[1371];
		array[0] = 231;
		array[2] = 24;
		array[3] = byte.MaxValue;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(4), 892483922u);
		array[8] = 1;
		array[9] = 23;
		array[10] = operation;
		BinaryPrimitives.WriteInt32LittleEndian(array.AsSpan(12), characterId);
		for (int i = 0; i < 23; i++)
		{
			int num = 3 + (i + 1) * 57;
			array[num] = checked((byte)i);
			if (items[i] != 0)
			{
				WriteRow(array.AsSpan(num + 1, 56), i, items[i], levels[i], counts[i], (appearances.Length != 0) ? appearances[i] : 0, (details.Length != 0) ? details[i] : default(RowDetail));
			}
		}
		return array;
	}

	public static void WriteRow(Span<byte> row, int slot, int item, int level, int count, int appearance = 0, RowDetail detail = default(RowDetail))
	{
		if (item < 0 || item > 65535 || level < 0 || level > 254 || count < 0)
		{
			throw new ArgumentException("Registro de equipo fuera del formato v925.");
		}
		Shop925Writer.WriteStorageRecord(row, checked(new Shop925Writer.StorageRecord((ushort)item, (byte)slot, RecordLevel925.Wire(item, level), (uint)count, detail.Expiry, detail.PeriodStart, detail.Posted, (ushort)appearance, detail.Sockets, detail.Grade, detail.Serial, detail.DyeColor)));
	}
}
