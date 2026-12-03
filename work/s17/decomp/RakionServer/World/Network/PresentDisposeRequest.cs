using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct PresentDisposeRequest(int PendingId)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out PresentDisposeRequest request)
	{
		request = default(PresentDisposeRequest);
		if (payload.Length < 4)
		{
			return false;
		}
		request = new PresentDisposeRequest(BinaryPrimitives.ReadInt32LittleEndian(payload));
		return true;
	}
}
