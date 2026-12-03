using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct CharacterSelectRequest(int CharacterId)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out CharacterSelectRequest request)
	{
		request = default(CharacterSelectRequest);
		if (payload.Length < 4)
		{
			return false;
		}
		request = new CharacterSelectRequest(BinaryPrimitives.ReadInt32LittleEndian(payload));
		return true;
	}
}
