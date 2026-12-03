namespace RakionServer.World.Domain;

public static class TunnelingRelayPolicy
{
	public static bool ShouldRelayAll(Field field, PlayerRec sender, PlayerRec target)
	{
		if (sender != target)
		{
			return ShouldRelay(field, sender, target);
		}
		return false;
	}

	public static bool ShouldRelayOne(Field field, PlayerRec sender, PlayerRec target)
	{
		return ShouldRelay(field, sender, target);
	}

	private static bool ShouldRelay(Field field, PlayerRec sender, PlayerRec target)
	{
		if (field.State == 2 && field.HasTunnelingClient && sender.Playing && target.InMatch)
		{
			if (!sender.UsesTunneling)
			{
				return target.UsesTunneling;
			}
			return true;
		}
		return false;
	}
}
