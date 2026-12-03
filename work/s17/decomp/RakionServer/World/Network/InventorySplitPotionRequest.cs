using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct InventorySplitPotionRequest(byte Cell, uint Quantity)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out InventorySplitPotionRequest request)
	{
		request = default(InventorySplitPotionRequest);
		if (payload.Length < 5)
		{
			return false;
		}
		request = new InventorySplitPotionRequest(payload[0], BinaryPrimitives.ReadUInt32LittleEndian(payload.Slice(1, payload.Length - 1)));
		return true;
	}
}
