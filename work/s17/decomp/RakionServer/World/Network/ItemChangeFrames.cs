using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public static class ItemChangeFrames
{
	public const byte Success = 0;

	public const byte Failed = 1;

	public static byte[] Result(byte status, ushort oldItemId, ushort newItemId)
	{
		byte[] obj = new byte[7] { 190, 0, status, 0, 0, 0, 0 };
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(3), oldItemId);
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(5), newItemId);
		return obj;
	}
}
