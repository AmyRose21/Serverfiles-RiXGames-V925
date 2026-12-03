using System;
using System.Buffers.Binary;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class ChristmasEventFrames925
{
	public const ushort BoxOpcode = 237;

	public const ushort NoticeOpcode = 238;

	public static byte[] FieldStatus(byte[] plain, ChristmasSpawn spawn)
	{
		byte[] array = new byte[20];
		plain.AsSpan(0, Math.Min(plain.Length, array.Length)).CopyTo(array);
		array[15] = 1;
		array[16] = spawn.Marker;
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(17), spawn.CreatureWord);
		return array;
	}

	public static byte[] NewRound(byte[] plain, ChristmasSpawn spawn)
	{
		byte[] array = new byte[15];
		plain.AsSpan(0, Math.Min(plain.Length, array.Length)).CopyTo(array);
		array[10] = 1;
		array[11] = spawn.Marker;
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(12), spawn.CreatureWord);
		return array;
	}

	public static byte[] BoxPayload(ChristmasBoxDrop drop)
	{
		byte[] obj = new byte[13]
		{
			drop.Seat, 0, 0, 0, 0, 0, 0, 0, 0, 0,
			0, 0, 0
		};
		BinaryPrimitives.WriteSingleLittleEndian(obj.AsSpan(1), drop.X);
		BinaryPrimitives.WriteSingleLittleEndian(obj.AsSpan(5), drop.Y);
		BinaryPrimitives.WriteSingleLittleEndian(obj.AsSpan(9), drop.Z);
		return obj;
	}

	public static byte[] NoticePayload(byte seat, ushort itemId, byte count)
	{
		byte[] obj = new byte[7] { seat, 0, 0, 0, 0, 0, 0 };
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(1), itemId);
		obj[3] = count;
		return obj;
	}
}
