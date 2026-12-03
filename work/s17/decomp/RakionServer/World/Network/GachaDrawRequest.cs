using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct GachaDrawRequest(ushort ChosenItemId, bool Redraw, bool UseTicket)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out GachaDrawRequest request)
	{
		request = default(GachaDrawRequest);
		if (payload.Length < 4)
		{
			return false;
		}
		request = new GachaDrawRequest(BinaryPrimitives.ReadUInt16LittleEndian(payload), payload[2] != 0, payload[3] != 0);
		return true;
	}
}
