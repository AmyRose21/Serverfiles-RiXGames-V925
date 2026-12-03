using System;

namespace RakionServer.World.Network;

public readonly record struct InventoryStackPotionRequest(byte Source, byte Destination)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out InventoryStackPotionRequest request)
	{
		request = default(InventoryStackPotionRequest);
		if (payload.Length < 2)
		{
			return false;
		}
		for (int i = 2; i < payload.Length; i++)
		{
			if (payload[i] != 0)
			{
				return false;
			}
		}
		request = new InventoryStackPotionRequest(payload[0], payload[1]);
		return true;
	}
}
