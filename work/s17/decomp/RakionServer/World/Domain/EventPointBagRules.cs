using System;

namespace RakionServer.World.Domain;

public static class EventPointBagRules
{
	public static int? Max(int itemId)
	{
		return itemId switch
		{
			10084 => 10000, 
			10109 => 100000, 
			_ => null, 
		};
	}

	public static int Roll(int itemId, Func<double> unit)
	{
		int num = Max(itemId) ?? throw new ArgumentOutOfRangeException("itemId");
		return 1 + Math.Min(num - 1, (int)((double)num * unit()));
	}
}
