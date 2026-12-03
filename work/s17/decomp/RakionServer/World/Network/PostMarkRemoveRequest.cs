using System;

namespace RakionServer.World.Network;

public readonly record struct PostMarkRemoveRequest(byte RemoverCell, byte TargetCell)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out PostMarkRemoveRequest request)
	{
		request = default(PostMarkRemoveRequest);
		if (payload.Length < 2)
		{
			return false;
		}
		request = new PostMarkRemoveRequest(payload[0], payload[1]);
		return true;
	}
}
