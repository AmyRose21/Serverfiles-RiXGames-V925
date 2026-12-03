using System;

namespace RakionServer.World.Network;

public readonly record struct ComposeRemoveRequest(byte RemoverSlot, byte TargetSlot)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out ComposeRemoveRequest request)
	{
		request = default(ComposeRemoveRequest);
		if (payload.Length < 2)
		{
			return false;
		}
		request = new ComposeRemoveRequest(payload[0], payload[1]);
		return true;
	}
}
