using System;
using System.Text;

namespace RakionServer.World.Network;

public readonly record struct BuddyNameChangeRequest(string Name)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out BuddyNameChangeRequest request)
	{
		request = default(BuddyNameChangeRequest);
		int num = payload.IndexOf<byte>(0);
		if ((num < 1 || num > 11) ? true : false)
		{
			return false;
		}
		request = new BuddyNameChangeRequest(Encoding.ASCII.GetString(payload.Slice(0, num)));
		return true;
	}
}
