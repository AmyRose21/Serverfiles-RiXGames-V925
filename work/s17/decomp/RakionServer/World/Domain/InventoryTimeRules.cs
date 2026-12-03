namespace RakionServer.World.Domain;

public static class InventoryTimeRules
{
	public static bool IsExpired(int limitTime, long nowMarker)
	{
		if (limitTime > 0)
		{
			return limitTime < nowMarker;
		}
		return false;
	}
}
