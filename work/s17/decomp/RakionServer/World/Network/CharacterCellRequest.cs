using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct CharacterCellRequest(uint CharacterId, byte Cell)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out CharacterCellRequest request)
	{
		request = default(CharacterCellRequest);
		if (payload.Length < 5)
		{
			return false;
		}
		request = new CharacterCellRequest(BinaryPrimitives.ReadUInt32LittleEndian(payload), payload[4]);
		return true;
	}
}
