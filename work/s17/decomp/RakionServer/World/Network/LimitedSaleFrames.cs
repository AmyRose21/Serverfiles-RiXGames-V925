using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class LimitedSaleFrames
{
	public const byte OpenType = 1;

	public const byte Closed = 0;

	public const byte OnSale = 1;

	public const byte ListOk = 0;

	public const byte RecountOk = 0;

	public const byte RecountError = 1;

	public static byte[] EventConfig(bool letterEvent)
	{
		return EventConfig(EventConfigFlags.LettersOnly(letterEvent));
	}

	public static byte[] EventConfig(EventConfigFlags flags)
	{
		byte[] array = new byte[21];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 196);
		array[2] = Flag(flags.OnePlusOne);
		array[6] = 1;
		array[7] = Flag(flags.Letters);
		array[8] = Flag(flags.Letters);
		array[9] = 1;
		array[11] = Flag(flags.Referrer);
		array[14] = 1;
		array[15] = Flag(flags.KillCount);
		array[16] = Flag(flags.PlayReward);
		array[17] = Flag(flags.EventTicket);
		array[19] = Flag(flags.SuperMode);
		return array;
	}

	private static byte Flag(bool on)
	{
		return on ? ((byte)1) : ((byte)0);
	}

	public static byte[] State(byte state, uint endMarker)
	{
		byte[] array = new byte[7];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 219);
		array[2] = state;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(3), endMarker);
		return array;
	}

	public static byte[] Items(IReadOnlyCollection<LimitedSaleItem> items)
	{
		byte[] array = new byte[6 + 9 * items.Count];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 216);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), (uint)items.Count);
		int num = 6;
		foreach (LimitedSaleItem item in items)
		{
			BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(num), item.ItemId);
			BinaryPrimitives.WriteInt32LittleEndian(array.AsSpan(num + 2), item.Price);
			BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(num + 6), item.Remaining);
			array[num + 8] = item.Currency;
			num += 9;
		}
		return array;
	}

	public static byte[] ListResult(byte status)
	{
		return new byte[3] { 215, 0, status };
	}

	public static byte[] Recount(ushort itemId, ushort remaining)
	{
		byte[] array = new byte[6];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 218);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(2), itemId);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(4), remaining);
		return array;
	}

	public static byte[] RecountResult(byte status)
	{
		return new byte[3] { 217, 0, status };
	}
}
