using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public static class PowerPackFrames925
{
	public const ushort Op = 133;

	public static byte[] Response(uint endMarker, byte status)
	{
		byte[] array = new byte[7];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 133);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), endMarker);
		array[6] = status;
		return array;
	}
}
