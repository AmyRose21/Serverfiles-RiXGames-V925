using System;
using System.Buffers.Binary;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class RoomRosterFrames
{
	private const int BotCompatibilityPort = 1183;

	public const int Snapshot925Length = 274;

	public const int MasterSeatOffset925 = 2;

	public const int OwnerFlagOffset925 = 3;

	public const int MasterPowerUserOffset925 = 269;

	internal const byte NoMasterSeat925 = 20;

	internal const byte OwnerFlag925 = 1;

	public const ushort PlayerJoinedOpcode925 = 56;

	public const int RoomBlock925Length = 1366;

	internal const ushort BotNetworkSlot925 = ushort.MaxValue;

	public static byte[] Snapshot925Body(Field field)
	{
		byte[] array = FieldInfoFrames.Record925(field, 270);
		array[269] = PowerUserFlag925(field.Master);
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(field.Id).WriteByte(MasterSeat925(field)).WriteByte(1)
			.WriteBytes(array);
		return packetWriter.ToArray();
	}

	internal static byte MasterSeat925(Field field)
	{
		int masterSlot = field.MasterSlot;
		if (masterSlot < 0 || masterSlot >= 20)
		{
			return 20;
		}
		return (byte)field.MasterSlot;
	}

	internal static byte PowerUserFlag925(ClientSession? master)
	{
		return (master?.PowerUserActiveAt(DateTime.Now) ?? false) ? ((byte)1) : ((byte)0);
	}

	public static byte[] MasterChanged925(byte seat, ClientSession? master)
	{
		return new byte[2]
		{
			seat,
			PowerUserFlag925(master)
		};
	}

	public static void BroadcastPlayerJoined(Field field, PlayerRec record, ClientSession? except = null)
	{
		byte[] array = PlayerJoined925(field, record, selfView: false);
		Log.Info("room", "0x38 a los demás de la sala {0}: asiento={1} estado={2} palabra={3:X4} (cabecera {4})", field.Id, array[1], array[2], BitConverter.ToUInt16(array, 3), Convert.ToHexString(array.AsSpan(0, 12)));
		field.BroadcastField(56, array, except);
	}

	internal static byte[] PlayerJoined925(Field field, PlayerRec record, bool selfView)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteByte(0).WriteByte((byte)record.Slot).WriteByte(record.State)
			.WriteBytes(PlayerBlock925(field, record, selfView));
		return packetWriter.ToArray();
	}

	private static byte[] PlayerBlock925(Field field, PlayerRec record, bool selfView)
	{
		if (record.Bot != null)
		{
			return RoomPlayerBlock925.ForBot(ushort.MaxValue, record.Bot);
		}
		if (record.Occupied && record.Session != null)
		{
			return record.Session.BuildRoomPlayerBlock925(record.Session.Slot);
		}
		byte[] array = new byte[1366];
		BinaryPrimitives.WriteUInt16LittleEndian(array, ushort.MaxValue);
		return array;
	}
}
