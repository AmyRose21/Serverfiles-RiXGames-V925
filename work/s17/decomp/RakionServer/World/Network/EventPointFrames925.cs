using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public static class EventPointFrames925
{
	public static class ShopStatus
	{
		public const byte Success = 0;

		public const byte Trading = 1;

		public const byte Failed = 2;

		public const byte NotEnoughPoints = 3;

		public const byte InventoryFull = 4;
	}

	public static byte[] BagOpened(byte cell, uint earned, uint total)
	{
		byte[] array = new byte[14];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 194);
		array[5] = cell;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(6), earned);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(10), total);
		return array;
	}

	public static byte[] Balance(uint total)
	{
		byte[] array = new byte[7];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 346);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(3), total);
		return array;
	}

	public static byte[] ShopResult(byte status, uint total)
	{
		byte[] array = new byte[7];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 137);
		array[2] = status;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(3), total);
		return array;
	}
}
