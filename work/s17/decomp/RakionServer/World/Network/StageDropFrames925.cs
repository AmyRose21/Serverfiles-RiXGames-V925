using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public static class StageDropFrames925
{
	public const ushort BoxOpcode = 343;

	public const ushort NoticeOpcode = 344;

	public static byte[] BoxPayload(uint id, StageBossKillReport report)
	{
		byte[] array = new byte[16];
		BinaryPrimitives.WriteUInt32LittleEndian(array, id);
		BinaryPrimitives.WriteSingleLittleEndian(array.AsSpan(4), report.X);
		BinaryPrimitives.WriteSingleLittleEndian(array.AsSpan(8), report.Y);
		BinaryPrimitives.WriteSingleLittleEndian(array.AsSpan(12), report.Z);
		return array;
	}

	public static byte[] NoticePayload(byte seat, uint id, ushort itemId)
	{
		byte[] array = new byte[43];
		array[0] = seat;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(1), id);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(5), itemId);
		return array;
	}
}
