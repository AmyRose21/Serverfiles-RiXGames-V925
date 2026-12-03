namespace RakionServer.World.Domain;

public static class RCashRules
{
	public static int? RedeemValue(int itemId)
	{
		return itemId switch
		{
			10202 => 3600, 
			10203 => 6000, 
			10204 => 12000, 
			10205 => 4500, 
			10206 => 7500, 
			10207 => 15000, 
			10240 => 10000, 
			10256 => 350, 
			_ => null, 
		};
	}

	public static bool IsRedeemable(int itemId)
	{
		return RedeemValue(itemId).HasValue;
	}

	public static bool RequiresPost(int itemId)
	{
		if (itemId >= 10205)
		{
			return itemId <= 10207;
		}
		return false;
	}
}
