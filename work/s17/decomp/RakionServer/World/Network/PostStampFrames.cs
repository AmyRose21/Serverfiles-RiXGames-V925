using System;
using System.Buffers.Binary;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class PostStampFrames
{
	public static byte[] Result(PostStampStatus status, PostStampRequest request, ushort usedToday)
	{
		byte[] obj = new byte[11]
		{
			155,
			0,
			(byte)status,
			0,
			0,
			0,
			0,
			0,
			0,
			0,
			0
		};
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(3), request.ItemId);
		obj[5] = request.ItemSlot;
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(6), request.StampId);
		obj[8] = request.StampSlot;
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(9), usedToday);
		return obj;
	}

	public static byte[] DailyLimit(ushort limit)
	{
		byte[] array = new byte[4];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 359);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(2), limit);
		return array;
	}
}
