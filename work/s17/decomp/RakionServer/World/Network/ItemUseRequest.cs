using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct ItemUseRequest(byte Slot, ushort ItemId)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out ItemUseRequest request)
	{
		request = default(ItemUseRequest);
		if (payload.Length < 3)
		{
			return false;
		}
		request = new ItemUseRequest(payload[0], BinaryPrimitives.ReadUInt16LittleEndian(payload.Slice(1, payload.Length - 1)));
		return true;
	}
}
