namespace RakionServer.World.Network;

public static class EventSwitchFrames925
{
	public static byte[] SuperMode(bool on)
	{
		return new byte[3]
		{
			97,
			1,
			Flag(on)
		};
	}

	public static byte[] HotTime(bool on)
	{
		return new byte[3]
		{
			32,
			1,
			Flag(on)
		};
	}

	public static byte[] EventTicket(bool on)
	{
		return new byte[3]
		{
			93,
			1,
			Flag(on)
		};
	}

	public static byte[] ReferrerResult(byte code)
	{
		return new byte[3] { 130, 0, code };
	}

	private static byte Flag(bool on)
	{
		return on ? ((byte)1) : ((byte)0);
	}
}
