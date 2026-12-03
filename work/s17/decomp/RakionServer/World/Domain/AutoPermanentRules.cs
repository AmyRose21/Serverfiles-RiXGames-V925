using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class AutoPermanentRules
{
	public const int MinutesPerDay = 1440;

	public static bool ShouldBecomePermanent(int periodStart, int limitTime, int requiredDays, long nowMarker)
	{
		if (periodStart <= 0 || limitTime <= 0 || requiredDays <= 0)
		{
			return false;
		}
		long num = periodStart + (long)requiredDays * 1440L;
		if (num <= limitTime)
		{
			return num <= nowMarker;
		}
		return false;
	}

	public static Dictionary<int, List<int>> GroupByRequiredDays(IEnumerable<(int ItemId, int Days)> items)
	{
		Dictionary<int, List<int>> dictionary = new Dictionary<int, List<int>>();
		foreach (var (num, num2) in items)
		{
			if (num2 > 0 && !TemporaryGiftRules.IsAlwaysTemporary(num))
			{
				if (!dictionary.TryGetValue(num2, out var value))
				{
					value = (dictionary[num2] = new List<int>());
				}
				value.Add(num);
			}
		}
		return dictionary;
	}
}
