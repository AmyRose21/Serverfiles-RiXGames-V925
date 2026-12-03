using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct PresentAcceptRequest(int PendingId, ushort Slot)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out PresentAcceptRequest request)
	{
		request = default(PresentAcceptRequest);
		if (payload.Length < 6)
		{
			return false;
		}
		request = new PresentAcceptRequest(BinaryPrimitives.ReadInt32LittleEndian(payload), BinaryPrimitives.ReadUInt16LittleEndian(payload.Slice(4, payload.Length - 4)));
		return true;
	}
}
