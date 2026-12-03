using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct LetterPickupRequest(byte Type, uint DropId)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out LetterPickupRequest request)
	{
		request = default(LetterPickupRequest);
		if (payload.Length < 5)
		{
			return false;
		}
		request = new LetterPickupRequest(payload[0], BinaryPrimitives.ReadUInt32LittleEndian(payload.Slice(1, payload.Length - 1)));
		return request.Type == 3;
	}
}
