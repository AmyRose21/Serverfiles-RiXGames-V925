namespace RakionServer.World.Domain;

public static class StatBuffRules
{
	private const int Hour = 60;

	private const int Day = 1440;

	public static StatBuffProduct? Product(int itemId)
	{
		return itemId switch
		{
			10018 => new StatBuffProduct(100, 60), 
			10019 => new StatBuffProduct(150, 60), 
			10020 => new StatBuffProduct(200, 4320), 
			10021 => new StatBuffProduct(300, 4320), 
			10022 => new StatBuffProduct(100, 10080), 
			10023 => new StatBuffProduct(200, 10080), 
			10024 => new StatBuffProduct(300, 10080), 
			10045 => new StatBuffProduct(100, 10080), 
			10124 => new StatBuffProduct(10, 43200), 
			_ => null, 
		};
	}

	public static bool IsActive(uint expiry, long nowMarker)
	{
		return expiry > nowMarker;
	}
}
