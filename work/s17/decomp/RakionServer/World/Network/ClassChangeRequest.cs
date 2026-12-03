using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct ClassChangeRequest(int CharacterId, byte ConsumableSlot, byte CurrentClass, byte NewClass)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out ClassChangeRequest request)
	{
		request = default(ClassChangeRequest);
		if (payload.Length < 7)
		{
			return false;
		}
		request = new ClassChangeRequest(BinaryPrimitives.ReadInt32LittleEndian(payload), payload[4], payload[5], payload[6]);
		return true;
	}
}
