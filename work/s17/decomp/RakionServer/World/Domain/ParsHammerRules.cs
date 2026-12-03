namespace RakionServer.World.Domain;

public static class ParsHammerRules
{
	public static bool IsHammer(int itemId)
	{
		if (itemId >= 10142)
		{
			return itemId <= 10144;
		}
		return false;
	}

	public static ParsHammerDecision Evaluate(bool renewable, int limitTime, int hammerPeriodMinutes, long nowMarker)
	{
		if (!renewable || limitTime <= 0 || hammerPeriodMinutes <= 0 || InventoryTimeRules.IsExpired(limitTime, nowMarker) || limitTime - nowMarker > hammerPeriodMinutes)
		{
			return new ParsHammerDecision(ParsHammerStatus.Unusable);
		}
		long num = nowMarker + hammerPeriodMinutes;
		if (num > int.MaxValue)
		{
			return new ParsHammerDecision(ParsHammerStatus.Unusable);
		}
		return new ParsHammerDecision(ParsHammerStatus.Renewed, (int)num);
	}
}
