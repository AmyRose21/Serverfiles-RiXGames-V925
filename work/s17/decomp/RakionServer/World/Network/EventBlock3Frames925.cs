using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.Text;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class EventBlock3Frames925
{
	public const ushort CashRankingOp = 245;

	public const ushort CashWinnersOp = 246;

	public const ushort CashUsedOp = 247;

	public const ushort CashReturnOp = 248;

	public const ushort NthWinnerOp = 331;

	public const ushort NthNoticeOp = 332;

	public const ushort Enchant20Op = 338;

	public const ushort CashGoalOp = 341;

	public const ushort PremiumPackOp = 355;

	public const int RankNameLength = 17;

	public const int NthNameLength = 13;

	private static byte[] Frame(ushort op, int length)
	{
		byte[] array = new byte[2 + length];
		BinaryPrimitives.WriteUInt16LittleEndian(array, op);
		return array;
	}

	private static void WriteName(Span<byte> target, string name)
	{
		int num = target.Length - 1;
		Encoding.ASCII.GetBytes((name.Length > num) ? name.Substring(0, num) : name, target.Slice(0, num));
	}

	public static byte[] CashReturn(uint endMarker, uint durationMinutes)
	{
		byte[] array = Frame(248, 8);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), endMarker);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(6), durationMinutes);
		return array;
	}

	public static byte[] CashUsed(long spent)
	{
		byte[] array = Frame(247, 4);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), (uint)Math.Clamp(spent, 0L, 4294967295L));
		return array;
	}

	public static byte[] CashRanking(ushort op, IReadOnlyList<CashRankEntry> entries)
	{
		int num = Math.Min(entries.Count, 50);
		byte[] array = Frame(op, 2 + num * 19);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(2), (ushort)num);
		for (int i = 0; i < num; i++)
		{
			Span<byte> destination = array.AsSpan(4 + i * 19, 19);
			BinaryPrimitives.WriteUInt16LittleEndian(destination, (ushort)entries[i].Place);
			WriteName(destination.Slice(2, 17), entries[i].Name);
		}
		return array;
	}

	public static byte[] CashGoal(int itemId)
	{
		byte[] array = Frame(341, 2);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(2), (ushort)itemId);
		return array;
	}

	public static byte[] NthWinner(long count)
	{
		byte[] array = Frame(331, 5);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(3), (uint)Math.Clamp(count, 0L, 4294967295L));
		return array;
	}

	public static byte[] NthNotice(string name, long count)
	{
		byte[] array = Frame(332, 18);
		WriteName(array.AsSpan(3, 13), name);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(16), (uint)Math.Clamp(count, 0L, 4294967295L));
		return array;
	}

	public static byte[] Enchant20(uint endMarker)
	{
		byte[] array = Frame(338, 4);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), endMarker);
		return array;
	}

	public static byte[] PremiumPack(byte result, int packId, uint value)
	{
		byte[] array = Frame(355, 8);
		array[2] = result;
		array[5] = (byte)Math.Clamp(packId, 0, 255);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(6), value);
		return array;
	}
}
