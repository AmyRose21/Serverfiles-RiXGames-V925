using System;

namespace RakionServer.World.Network;

public readonly record struct ExtractRequest(byte ConsumableSlot, byte SourceSlot, byte TargetSlot)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out ExtractRequest request)
	{
		request = default(ExtractRequest);
		if (payload.Length < 3)
		{
			return false;
		}
		request = new ExtractRequest(payload[0], payload[1], payload[2]);
		return true;
	}
}
