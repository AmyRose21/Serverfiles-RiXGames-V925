using System;

namespace RakionServer.World.Network;

internal static class PeerEndpointFrame925
{
	public const ushort Opcode = 98;

	public const int Length = 13;

	public static byte[] Build(byte senderSeat, byte[] senderBlock)
	{
		byte[] array = new byte[13]
		{
			senderSeat, 0, 0, 0, 0, 0, 0, 0, 0, 0,
			0, 0, 0
		};
		senderBlock.AsSpan(34, 6).CopyTo(array.AsSpan(1));
		senderBlock.AsSpan(40, 6).CopyTo(array.AsSpan(7));
		return array;
	}
}
