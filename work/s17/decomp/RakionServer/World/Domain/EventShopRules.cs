namespace RakionServer.World.Domain;

public static class EventShopRules
{
	public const byte CounterUseType = 43;

	public static bool IsListed(int eventPointPrice)
	{
		return eventPointPrice > 0;
	}

	public static bool RoutesToCounter(byte useType)
	{
		return useType == 43;
	}
}
