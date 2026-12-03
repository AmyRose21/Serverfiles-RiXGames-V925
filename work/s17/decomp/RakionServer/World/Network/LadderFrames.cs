using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class LadderFrames
{
	public const ushort ListOpcode = 160;

	public const ushort SearchOpcode = 183;

	public const ushort CancelOpcode = 184;

	public const ushort ResultsOpcode = 166;

	public const ushort LevelTableOpcode = 168;

	public const ushort CharacterOpcode = 195;

	public const int BlockLength = 20;

	public const int ResultRecordLength = 43;

	public const byte Ok = 0;

	public const byte Unavailable = 1;

	public const byte InvalidRequest = 2;

	public const byte AlreadySearching = 3;

	public const byte Busy = 4;

	public const byte NotSearching = 5;

	public static bool TryParseSearch(ReadOnlySpan<byte> payload, out byte mode, out byte total, out byte[] extra)
	{
		mode = (total = 0);
		extra = Array.Empty<byte>();
		if (payload.Length < 2)
		{
			return false;
		}
		mode = payload[0];
		total = payload[1];
		extra = payload.Slice(2, payload.Length - 2).ToArray();
		return true;
	}

	public static bool TryParseCancel(ReadOnlySpan<byte> payload, out byte mode)
	{
		mode = (byte)((payload.Length > 0) ? payload[0] : 0);
		return payload.Length > 0;
	}

	public static byte[] EmptyList()
	{
		return Frame(160, default(byte));
	}

	public static byte[] SearchAck(byte mode, byte total, byte status)
	{
		return Frame(183, mode, total, status);
	}

	public static byte[] CancelAck(byte mode, byte status)
	{
		return Frame(184, mode, status);
	}

	public static byte[] LevelTable()
	{
		byte[] array = new byte[103];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 168);
		array[2] = 20;
		for (int i = 1; i <= 20; i++)
		{
			int num = 3 + (i - 1) * 5;
			array[num] = (byte)i;
			BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(num + 1), LadderRules.LevelEnd(i));
		}
		return array;
	}

	public static byte[] Block(LadderRecord record)
	{
		byte[] array = new byte[20];
		WriteBlock(array, record);
		return array;
	}

	public static void WriteBlock(Span<byte> block, LadderRecord record)
	{
		block[0] = record.Level;
		ref Span<byte> reference = ref block;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(1, reference.Length - 1), record.Points);
		reference = ref block;
		BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(5, reference.Length - 5), record.Wins);
		reference = ref block;
		BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(7, reference.Length - 7), record.Losses);
		reference = ref block;
		BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(9, reference.Length - 9), record.Draws);
		reference = ref block;
		BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(11, reference.Length - 11), record.Disconnects);
		reference = ref block;
		BinaryPrimitives.WriteInt16LittleEndian(reference.Slice(13, reference.Length - 13), record.Streak);
		reference = ref block;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(15, reference.Length - 15), record.Ranking);
		block[19] = record.RankSymbol;
	}

	public static byte[] Character(int characterId, LadderRecord record)
	{
		byte[] array = new byte[26];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 195);
		BinaryPrimitives.WriteInt32LittleEndian(array.AsSpan(2), characterId);
		WriteBlock(array.AsSpan(6), record);
		return array;
	}

	public static byte[] Results(byte winner, IReadOnlyList<(byte Seat, LadderRecord Record)> rows)
	{
		int num = Math.Min(rows.Count, 255);
		byte[] array = new byte[4 + num * 43];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 166);
		byte[] array2 = array;
		array2[2] = winner switch
		{
			0 => 2, 
			1 => 5, 
			_ => 0, 
		};
		array[3] = (byte)num;
		for (int i = 0; i < num; i++)
		{
			Span<byte> span = array.AsSpan(4 + i * 43, 43);
			LadderRecord item = rows[i].Record;
			span[0] = rows[i].Seat;
			span[27] = item.Level;
			ref Span<byte> reference = ref span;
			BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(28, reference.Length - 28), item.Points);
			span[32] = item.RankSymbol;
			reference = ref span;
			BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(33, reference.Length - 33), item.Wins);
			reference = ref span;
			BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(35, reference.Length - 35), item.Losses);
			reference = ref span;
			BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(37, reference.Length - 37), item.Draws);
			reference = ref span;
			BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(39, reference.Length - 39), item.Disconnects);
			reference = ref span;
			BinaryPrimitives.WriteInt16LittleEndian(reference.Slice(41, reference.Length - 41), item.Streak);
		}
		return array;
	}

	private static byte[] Frame(ushort opcode, params byte[] body)
	{
		byte[] array = new byte[2 + body.Length];
		BinaryPrimitives.WriteUInt16LittleEndian(array, opcode);
		body.CopyTo(array, 2);
		return array;
	}
}
