using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct ItemCellRequest(ushort ItemId, byte Cell)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out ItemCellRequest request)
	{
		request = default(ItemCellRequest);
		if (payload.Length < 3)
		{
			return false;
		}
		request = new ItemCellRequest(BinaryPrimitives.ReadUInt16LittleEndian(payload), payload[2]);
		return true;
	}
}
