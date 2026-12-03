using System;
using System.Text;

namespace RakionServer.World.Network;

public readonly record struct CharacterCreateRequest(string Name, byte Class, byte Slot)
{
	public static bool TryParse925(ReadOnlySpan<byte> payload, out CharacterCreateRequest request)
	{
		request = default(CharacterCreateRequest);
		if (payload.Length < 16 || payload.Length > 27)
		{
			return false;
		}
		int num = payload.Slice(0, 13).IndexOf<byte>(0);
		if (num < 1 || payload[13] >= 6 || payload[14] >= 6)
		{
			return false;
		}
		for (int i = num; i < 13; i++)
		{
			if (payload[i] != 0)
			{
				return false;
			}
		}
		for (int j = 16; j < payload.Length; j++)
		{
			if (payload[j] != 0)
			{
				return false;
			}
		}
		request = new CharacterCreateRequest(Encoding.ASCII.GetString(payload.Slice(0, num)), payload[13], payload[14]);
		return true;
	}
}
