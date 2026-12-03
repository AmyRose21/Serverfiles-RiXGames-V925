using System;
using System.Text;

namespace RakionServer.World.Network;

public readonly record struct CharacterGetUserNameRequest(string Value)
{
	public bool IsWithinOriginalLimit => Value.Length < 13;

	public static bool TryParse(ReadOnlySpan<byte> payload, out CharacterGetUserNameRequest request)
	{
		request = default(CharacterGetUserNameRequest);
		int num = payload.IndexOf<byte>(0);
		if (num < 0)
		{
			return false;
		}
		request = new CharacterGetUserNameRequest(Encoding.ASCII.GetString(payload.Slice(0, num)));
		return true;
	}
}
