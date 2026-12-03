using System;

namespace RakionServer.World.Domain;

public static class Enchant20Rules
{
	public const int ItemId = 10165;

	public const int DefaultMinutes = 43200;

	public static int Minutes(int periodMinutes, int shopDays = 0)
	{
		if (periodMinutes <= 0)
		{
			if (shopDays <= 0)
			{
				return 43200;
			}
			return shopDays * 24 * 60;
		}
		return periodMinutes;
	}

	public static uint LobbyExpiry(uint buffExpiry, uint eventEnd, long nowMarker)
	{
		uint num = Math.Max(buffExpiry, eventEnd);
		if (num <= nowMarker)
		{
			return 0u;
		}
		return num;
	}
}
