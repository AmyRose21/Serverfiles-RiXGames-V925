using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct PackageRequest(uint CharacterId, ushort ItemId, byte Cell)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out PackageRequest request)
	{
		request = default(PackageRequest);
		if (payload.Length < 7)
		{
			return false;
		}
		request = new PackageRequest(BinaryPrimitives.ReadUInt32LittleEndian(payload), BinaryPrimitives.ReadUInt16LittleEndian(payload.Slice(4, payload.Length - 4)), payload[6]);
		return true;
	}
}
