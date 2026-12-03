using System;

namespace RakionServer.World.Domain;

public static class MegaphoneRules
{
	public const int ChannelProduct = 10106;

	public const int WorldProduct = 10107;

	public const int MaxTextLength = 80;

	public static readonly TimeSpan Cooldown = TimeSpan.FromSeconds(60L);

	public static MegaphoneScope? ScopeOf(int itemId)
	{
		return itemId switch
		{
			10106 => MegaphoneScope.Channel, 
			10107 => MegaphoneScope.World, 
			_ => null, 
		};
	}

	public static bool CoolingDown(long lastUseTicks, long nowTicks)
	{
		if (lastUseTicks != 0L)
		{
			return nowTicks - lastUseTicks < (long)Cooldown.TotalMilliseconds;
		}
		return false;
	}
}
