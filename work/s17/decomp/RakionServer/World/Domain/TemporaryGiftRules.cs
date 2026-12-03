namespace RakionServer.World.Domain;

public static class TemporaryGiftRules
{
	public const int BonusJewelryDays = 7;

	public static bool IsAlwaysTemporary(int itemId)
	{
		if (itemId == 19055 || itemId == 19546)
		{
			return true;
		}
		return false;
	}

	public static int LimitTime(int itemId, long nowMarker)
	{
		if (!IsAlwaysTemporary(itemId))
		{
			return 0;
		}
		return checked((int)(nowMarker + 10080));
	}

	public static int LimitTime(int itemId, int inheritedLimit, long nowMarker)
	{
		if (!IsAlwaysTemporary(itemId))
		{
			return inheritedLimit;
		}
		return LimitTime(itemId, nowMarker);
	}
}
