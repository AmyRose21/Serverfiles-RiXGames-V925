using System;
using System.Buffers.Binary;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class ZombieFrames925
{
	public const ushort RespawnOpcode = 284;

	private const int FieldStatusBody = 18;

	private const int NewRoundBody = 13;

	public static byte[] FieldStatus(byte[] frame, byte hostSeat, bool joinedInProgress)
	{
		byte[] array = Extend(frame, 18);
		array[14] = (joinedInProgress ? ((byte)1) : ((byte)0));
		array[19] = hostSeat;
		return array;
	}

	public static byte[] NewRound(byte[] frame, byte hostSeat)
	{
		byte[] array = Extend(frame, 13);
		array[14] = hostSeat;
		return array;
	}

	public static byte[] RespawnPayload(ZombieRespawn respawn)
	{
		byte[] obj = new byte[13]
		{
			respawn.Seat, 0, 0, 0, 0, 0, 0, 0, 0, 0,
			0, 0, 0
		};
		BinaryPrimitives.WriteSingleLittleEndian(obj.AsSpan(1), respawn.Position.X);
		BinaryPrimitives.WriteSingleLittleEndian(obj.AsSpan(5), respawn.Position.Y);
		BinaryPrimitives.WriteSingleLittleEndian(obj.AsSpan(9), respawn.Position.Z);
		return obj;
	}

	private static byte[] Extend(byte[] frame, int body)
	{
		byte[] array = new byte[Math.Max(frame.Length, 2 + body)];
		frame.CopyTo(array, 0);
		return array;
	}
}
