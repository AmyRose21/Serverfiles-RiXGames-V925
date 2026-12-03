using System;

namespace RakionServer.World.Network;

public readonly record struct SocketRequest(byte TargetSlot, byte Index, byte ToolSlot)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out SocketRequest request)
	{
		request = default(SocketRequest);
		if (payload.Length < 3)
		{
			return false;
		}
		request = new SocketRequest(payload[0], payload[1], payload[2]);
		return true;
	}
}
