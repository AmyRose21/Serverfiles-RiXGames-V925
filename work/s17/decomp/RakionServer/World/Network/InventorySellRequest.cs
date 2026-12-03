using System;

namespace RakionServer.World.Network;

public readonly record struct InventorySellRequest(byte Slot)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out InventorySellRequest request)
	{
		request = default(InventorySellRequest);
		if (payload.Length < 1)
		{
			return false;
		}
		request = new InventorySellRequest(payload[0]);
		return true;
	}
}
