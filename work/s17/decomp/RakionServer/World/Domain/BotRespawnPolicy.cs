namespace RakionServer.World.Domain;

public static class BotRespawnPolicy
{
	public const int CompetitiveDelayMs = 7000;

	public static int DelayMs(byte mode)
	{
		if ((uint)(mode - 2) > 2u)
		{
			return 0;
		}
		return 7000;
	}
}
