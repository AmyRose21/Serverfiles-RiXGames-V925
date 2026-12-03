namespace RakionServer.World.Domain;

public static class StageEventPointRules
{
	public const uint Normal = 5u;

	public const uint PowerUser = 10u;

	public static uint PointsFor(bool powerUserActive)
	{
		if (!powerUserActive)
		{
			return 5u;
		}
		return 10u;
	}
}
