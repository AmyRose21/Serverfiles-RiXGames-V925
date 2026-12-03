using System;
using System.Buffers.Binary;
using System.Text;

namespace RakionServer.World.Network;

public readonly record struct CharacterDeleteRequest(int CharacterId, string DeleteKey)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out CharacterDeleteRequest request)
	{
		request = default(CharacterDeleteRequest);
		if (payload.Length < 5)
		{
			return false;
		}
		ReadOnlySpan<byte> span = payload.Slice(4, payload.Length - 4);
		int num = span.IndexOf<byte>(0);
		if (num < 0 && span.Length < 10)
		{
			return false;
		}
		int length = Math.Min((num < 0) ? span.Length : num, 10);
		request = new CharacterDeleteRequest(BinaryPrimitives.ReadInt32LittleEndian(payload), Encoding.ASCII.GetString(span.Slice(0, length)));
		return true;
	}
}
