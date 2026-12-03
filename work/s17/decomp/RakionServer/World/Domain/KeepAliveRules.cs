namespace RakionServer.World.Domain;

public static class KeepAliveRules
{
	public static bool IsLate(long elapsedMilliseconds)
	{
		return elapsedMilliseconds > 90000;
	}
}
