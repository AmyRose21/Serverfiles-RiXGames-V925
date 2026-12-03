using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class EventBlock2Frames925
{
	public const ushort PlayRewardOp = 333;

	public const ushort AttendanceOp = 347;

	public const ushort PrizeOp = 348;

	public const ushort SpecialDiscountOp = 351;

	public const ushort SaleEventOp = 174;

	public const byte PlayRewardOk = 0;

	public const byte PlayRewardDbError = 2;

	public const byte SaleOff = 0;

	public const byte SaleOn = 2;

	private static byte[] Frame(ushort op, int length)
	{
		byte[] array = new byte[2 + length];
		BinaryPrimitives.WriteUInt16LittleEndian(array, op);
		return array;
	}

	private static byte Clamp(int value)
	{
		return (byte)Math.Clamp(value, 0, 255);
	}

	public static byte[] PlayReward(PlayRewardState state, PlayRewardConfig config, bool given, byte result = 0)
	{
		byte[] array = Frame(333, 6);
		array[2] = result;
		array[3] = Clamp(state.Played);
		array[4] = Clamp(config.RoundsNeeded);
		array[5] = Clamp(state.Given);
		array[6] = Clamp(config.DailyMax);
		array[7] = (given ? ((byte)1) : ((byte)0));
		return array;
	}

	public static byte[] Attendance(int stamps, IReadOnlyList<int> gifts)
	{
		byte[] array = Frame(347, 21);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(3), (ushort)Math.Clamp(stamps, 0, 8));
		for (int i = 0; i < 8 && i < gifts.Count; i++)
		{
			BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(7 + 2 * i), (ushort)gifts[i]);
		}
		return array;
	}

	public static byte[] SpecialDiscount(int bought, int limit)
	{
		byte[] array = Frame(351, 7);
		array[2] = 0;
		array[3] = Clamp(bought);
		array[4] = Clamp(limit);
		return array;
	}

	public static byte[] SaleEvent(SaleEventConfig config, bool on)
	{
		byte[] array = Frame(174, 7);
		if (!on)
		{
			return array;
		}
		array[2] = 2;
		array[3] = config.Percent;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(4), config.TypeMask);
		array[8] = config.Category;
		return array;
	}

	public static byte[] EventPrize(ushort itemId, ushort count, ushort origin, ushort type, byte mode = 1)
	{
		byte[] array = Frame(348, 9);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(2), itemId);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(4), count);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(6), origin);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(8), type);
		array[10] = mode;
		return array;
	}
}
