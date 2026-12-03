using System;

namespace RakionServer.World.Network;

public readonly record struct ItemChangeRequest(byte ConsumableSlot, byte TargetSlot, byte OldClass, byte NewClass)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out ItemChangeRequest request)
	{
		request = default(ItemChangeRequest);
		if (payload.Length < 4)
		{
			return false;
		}
		request = new ItemChangeRequest(payload[0], payload[1], payload[2], payload[3]);
		return true;
	}
}
