using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct Present925Request((byte Row, int PendingId)[] Entries)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out Present925Request request)
	{
		request = default(Present925Request);
		if (payload.Length < 1)
		{
			return false;
		}
		int num = payload[0];
		bool flag = ((num < 1 || num > 10) ? true : false);
		if (flag || payload.Length < 1 + num * 6)
		{
			return false;
		}
		(byte, int)[] array = new(byte, int)[num];
		for (int i = 0; i < num; i++)
		{
			ReadOnlySpan<byte> readOnlySpan = payload.Slice(1 + i * 6, 6);
			array[i] = (readOnlySpan[0], BinaryPrimitives.ReadInt32LittleEndian(readOnlySpan.Slice(2, readOnlySpan.Length - 2)));
		}
		request = new Present925Request(array);
		return true;
	}
}
