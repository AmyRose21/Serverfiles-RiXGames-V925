using System;
using System.Buffers.Binary;
using System.Text;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

internal static class RoomJoinFrame925
{
	public const ushort Opcode = 161;

	private const int SeatCount = 20;

	private const int WireEmpty = 1;

	private const int WireOccupiedBase = 1;

	public static byte[] Build(Field field, PlayerRec self)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteByte(0).WriteWord(field.Id).WriteByte((byte)self.Slot)
			.WriteByte(field.MapId)
			.WriteByte(WireMode(field))
			.WriteCString(field.Name)
			.WriteByte(RoomRosterFrames.MasterSeat925(field));
		for (int i = 0; i < 20; i++)
		{
			WriteSeat(packetWriter, field.Slots[i]);
		}
		return packetWriter.ToArray();
	}

	private static byte WireMode(Field field)
	{
		byte[] createRecord = field.CreateRecord925;
		if (createRecord == null || createRecord.Length <= 253 || createRecord[253] != 8)
		{
			return field.Mode;
		}
		return 8;
	}

	private static void WriteSeat(PacketWriter writer, PlayerRec record)
	{
		byte[] array = SeatBlock(record);
		if (array == null)
		{
			writer.WriteByte(1);
			return;
		}
		writer.WriteByte((byte)(record.State + 1)).WriteWord(0).WriteUInt32(0u)
			.WriteCString(ReadText(array, 7))
			.WriteByte(array[50])
			.WriteByte(0)
			.WriteByte(array[52])
			.WriteUInt32(0u);
		for (int i = 0; i < 5; i++)
		{
			writer.WriteWord(0);
		}
		writer.WriteUInt32(0u).WriteByte(0).WriteWord(0);
		for (int j = 0; j < 23; j++)
		{
			int num = 78 + j * 56;
			writer.WriteWord(BinaryPrimitives.ReadUInt16LittleEndian(array.AsSpan(num))).WriteByte(array[num + 2]);
		}
		writer.WriteBytes(array.AsSpan(34, 6).ToArray()).WriteBytes(array.AsSpan(40, 6).ToArray());
	}

	private static byte[]? SeatBlock(PlayerRec record)
	{
		if (!record.Occupied)
		{
			return null;
		}
		if (record.Bot != null)
		{
			return RoomPlayerBlock925.ForBot(0, record.Bot);
		}
		return record.Session?.BuildRoomPlayerBlock925(0);
	}

	private static string ReadText(byte[] block, int offset)
	{
		int num = Array.IndexOf(block, (byte)0, offset, 13);
		if (num < 0)
		{
			num = offset + 13;
		}
		return Encoding.ASCII.GetString(block, offset, num - offset);
	}
}
