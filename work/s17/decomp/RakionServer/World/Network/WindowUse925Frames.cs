using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public static class WindowUse925Frames
{
	public const byte Ok = 0;

	public const byte StatBuffAlreadyActive = 1;

	public const byte StatBuffFailed = 2;

	public const byte PuStatFailed = 1;

	public const byte PostMarkDbError = 1;

	public const byte PostMarkNotPosted = 3;

	public const byte AdventurerAlreadyApplied = 2;

	public const byte AdventurerLevelTooHigh = 3;

	public const byte Failed = 1;

	public static byte[] StatBuff(byte result, uint characterId, ushort stats, uint expiry, byte cell)
	{
		byte[] array = new byte[14];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 150);
		array[2] = result;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(3), characterId);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(7), stats);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(9), expiry);
		array[13] = cell;
		return array;
	}

	public static byte[] PuStat(byte result, byte cell, uint shown, uint total)
	{
		byte[] array = new byte[12];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 188);
		array[2] = result;
		array[3] = cell;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(4), shown);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(8), total);
		return array;
	}

	public static byte[] AdventurerPackage(byte result, byte cell, uint value)
	{
		byte[] array = new byte[8];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 185);
		array[2] = result;
		array[3] = cell;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(4), value);
		return array;
	}

	public static byte[] PackagePosted(byte result, byte cell)
	{
		return Rejected(197, 5, result, cell, 3);
	}

	public static byte[] CapsuleOpened(byte result, byte cell, ushort capsuleId)
	{
		byte[] array = new byte[6];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 171);
		array[2] = result;
		array[3] = cell;
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(4), capsuleId);
		return array;
	}

	public static byte[] CubeUsed(byte result, ItemCellRequest request, uint usedAt, bool posted)
	{
		byte[] array = new byte[16];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 203);
		array[2] = result;
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(3), request.ItemId);
		array[5] = request.Cell;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(6), usedAt);
		array[15] = (posted ? ((byte)1) : ((byte)0));
		return array;
	}

	public static byte[] Dyed(byte result, byte garmentCell, uint color)
	{
		byte[] array = new byte[8];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 300);
		array[2] = result;
		array[3] = garmentCell;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(4), color);
		return array;
	}

	public static byte[] PostMarkRemoved(byte result)
	{
		return new byte[3] { 73, 1, result };
	}

	public static byte[] Rejected(ushort opcode, int length, byte result, byte cell, int cellOffset)
	{
		byte[] array = new byte[2 + length];
		BinaryPrimitives.WriteUInt16LittleEndian(array, opcode);
		array[2] = result;
		if (cellOffset < length)
		{
			array[2 + cellOffset] = cell;
		}
		return array;
	}
}
