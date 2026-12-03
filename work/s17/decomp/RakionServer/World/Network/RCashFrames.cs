using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public static class RCashFrames
{
	public const byte GoldWon = 1;

	public const byte RCashReceived = 2;

	public static byte[] Received(uint amount)
	{
		return Build(2, amount);
	}

	public static byte[] GoldWonFrame(uint gold)
	{
		return Build(1, gold);
	}

	private static byte[] Build(byte type, uint amount)
	{
		byte[] obj = new byte[7] { 23, 1, type, 0, 0, 0, 0 };
		BinaryPrimitives.WriteUInt32LittleEndian(obj.AsSpan(3), amount);
		return obj;
	}
}
