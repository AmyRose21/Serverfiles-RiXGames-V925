using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class ParsHammerFrames
{
	public static byte[] Result(ParsHammerStatus status)
	{
		return new byte[4]
		{
			33,
			1,
			(byte)status,
			0
		};
	}
}
