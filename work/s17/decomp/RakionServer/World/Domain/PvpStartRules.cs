namespace RakionServer.World.Domain;

public static class PvpStartRules
{
	public const int MinPlayers = 2;

	public const byte ShortageStatus = 1;

	public static bool CanStart(byte mode, int players, int masterAuthority)
	{
		if (mode != 0 && players < 2)
		{
			return masterAuthority >= 2;
		}
		return true;
	}
}
