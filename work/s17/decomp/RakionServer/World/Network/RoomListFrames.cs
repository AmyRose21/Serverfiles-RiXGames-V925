using System;
using System.Buffers.Binary;
using System.Net;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class RoomListFrames
{
	public const int Entry925Length = 113;

	private const int NameOffset925 = 25;

	private const int NameSize925 = 41;

	internal const int KindOffset925 = 68;

	internal const int MasterPowerUserOffset925 = 106;

	public static void WriteEntry(PacketWriter writer, RoomListSnapshot field)
	{
		writer.WriteWord(field.FieldId).WriteByte(field.HasPassword ? 1 : 0).WriteByte(field.InGame ? 1 : 0)
			.WriteByte(field.MapId)
			.WriteByte(field.Mode)
			.WriteByte(field.MinLevel)
			.WriteByte(field.MaxLevel)
			.WriteByte(field.LevelRangeCode)
			.WriteByte(field.Round)
			.WriteByte(field.MaxRounds)
			.WriteByte(field.PlayerCount)
			.WriteByte(field.MaxPlayers)
			.WriteInt32(field.MasterUserId)
			.WriteWord(field.MasterSeat)
			.WriteInt32(0)
			.WriteWord(0)
			.WriteCString(field.Name)
			.WriteWord(field.Marker);
	}

	public static byte[] Entry925(RoomListSnapshot field)
	{
		byte[] array = new byte[113];
		BitConverter.TryWriteBytes(array.AsSpan(0), field.FieldId);
		array[2] = (field.HasPassword ? ((byte)1) : ((byte)0));
		array[3] = (field.InGame ? ((byte)1) : ((byte)0));
		array[4] = field.MapId;
		bool flag = field.Mode >= 3;
		array[5] = (byte)(field.ClanWar ? 3 : (flag ? 2 : field.Mode));
		array[6] = (flag ? field.Mode : field.GameType);
		array[7] = field.MinLevel;
		array[8] = field.MaxLevel;
		array[9] = field.Round;
		array[10] = field.MaxRounds;
		array[11] = field.PlayerCount;
		array[12] = field.MaxPlayers;
		WriteMasterEndpoints(array, field);
		GameText.Write(field.Name, array.AsSpan(25, 40));
		BitConverter.TryWriteBytes(array.AsSpan(66), field.Marker);
		array[68] = field.LevelRangeCode;
		array[106] = (field.MasterPowerUser ? ((byte)1) : ((byte)0));
		return array;
	}

	private static void WriteMasterEndpoints(byte[] entry, RoomListSnapshot field)
	{
		if (field.MasterObserved == null)
		{
			BitConverter.TryWriteBytes(entry.AsSpan(13), field.MasterUserId);
			BitConverter.TryWriteBytes(entry.AsSpan(17), field.MasterSeat);
		}
		else
		{
			WriteEndpoint(entry.AsSpan(13), field.MasterObserved);
			WriteEndpoint(entry.AsSpan(19), field.MasterAdvertised ?? field.MasterObserved);
		}
	}

	private static void WriteEndpoint(Span<byte> destination, IPEndPoint endpoint)
	{
		endpoint.Address.MapToIPv4().GetAddressBytes().CopyTo(destination);
		BinaryPrimitives.WriteUInt16BigEndian(destination.Slice(4, destination.Length - 4), (ushort)endpoint.Port);
	}
}
