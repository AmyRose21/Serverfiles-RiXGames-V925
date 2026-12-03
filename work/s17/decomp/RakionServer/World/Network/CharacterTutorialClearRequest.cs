using System;

namespace RakionServer.World.Network;

public static class CharacterTutorialClearRequest
{
	public static bool TryParse(ReadOnlySpan<byte> payload)
	{
		ReadOnlySpan<byte> readOnlySpan = payload;
		for (int i = 0; i < readOnlySpan.Length; i++)
		{
			if (readOnlySpan[i] != 0)
			{
				return false;
			}
		}
		return true;
	}
}
