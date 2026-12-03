using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct CharacterStateClearRequest(byte PaymentType, ushort PaymentValue)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out CharacterStateClearRequest request)
	{
		request = default(CharacterStateClearRequest);
		if (payload.IsEmpty)
		{
			return false;
		}
		byte b = payload[0];
		if (b == 0)
		{
			request = new CharacterStateClearRequest(0, 0);
			return true;
		}
		if (payload.Length < 3)
		{
			return false;
		}
		request = new CharacterStateClearRequest(b, BinaryPrimitives.ReadUInt16LittleEndian(payload.Slice(1, payload.Length - 1)));
		return true;
	}
}
