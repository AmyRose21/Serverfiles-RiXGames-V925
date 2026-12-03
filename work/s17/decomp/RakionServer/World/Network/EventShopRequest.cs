using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct EventShopRequest(ushort ItemId)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out EventShopRequest request)
	{
		request = default(EventShopRequest);
		if (payload.Length < 2)
		{
			return false;
		}
		request = new EventShopRequest(BinaryPrimitives.ReadUInt16LittleEndian(payload));
		return request.ItemId != 0;
	}
}
