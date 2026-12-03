using System;
using System.Text;

namespace RakionServer.World.Network;

public readonly record struct CharacterRename925Request(byte Cell, string Name)
{
	public const int ChangingNameItem = 10005;

	public static bool TryParse(ReadOnlySpan<byte> payload, out CharacterRename925Request request)
	{
		request = default(CharacterRename925Request);
		if (payload.Length >= 3)
		{
			if (payload[payload.Length - 1] == 0)
			{
				ReadOnlySpan<byte> readOnlySpan = payload.Slice(1, payload.Length - 1 - 1);
				if (readOnlySpan.Length > 11 || readOnlySpan.IndexOf<byte>(0) >= 0)
				{
					return false;
				}
				request = new CharacterRename925Request(payload[0], Encoding.ASCII.GetString(readOnlySpan));
				return true;
			}
		}
		return false;
	}
}
