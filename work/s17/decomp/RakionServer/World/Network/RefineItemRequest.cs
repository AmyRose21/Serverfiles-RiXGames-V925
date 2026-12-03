using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct RefineItemRequest(ushort ItemId, byte Cell)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out RefineItemRequest request)
	{
		request = default(RefineItemRequest);
		if (payload.Length < 3)
		{
			return false;
		}
		request = new RefineItemRequest(BinaryPrimitives.ReadUInt16LittleEndian(payload), payload[2]);
		return true;
	}
}
