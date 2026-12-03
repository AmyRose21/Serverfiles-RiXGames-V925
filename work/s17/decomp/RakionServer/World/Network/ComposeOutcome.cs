using System;

namespace RakionServer.World.Network;

public readonly record struct ComposeOutcome(byte Status, byte[] ConsumedCells)
{
	public static ComposeOutcome Failed(byte status)
	{
		return new ComposeOutcome(status, Array.Empty<byte>());
	}
}
