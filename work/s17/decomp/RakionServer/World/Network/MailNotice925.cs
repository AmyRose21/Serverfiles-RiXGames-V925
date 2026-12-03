using System;

namespace RakionServer.World.Network;

public static class MailNotice925
{
	public static byte[] Body(int count)
	{
		return new byte[3]
		{
			0,
			(byte)Math.Clamp(count, 0, 255),
			0
		};
	}

	public static bool ShouldNotify(int previous, int count)
	{
		if (previous >= 0)
		{
			return count > previous;
		}
		return false;
	}
}
