namespace RakionServer.World.Network;

public static class FieldForceChangeTeamFrames
{
	public static byte[] Changed(byte oldSeat, byte newSeat)
	{
		return new byte[3] { 0, oldSeat, newSeat };
	}

	public static byte[] Denied()
	{
		return new byte[1] { 2 };
	}
}
