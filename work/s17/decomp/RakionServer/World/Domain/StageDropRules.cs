using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class StageDropRules
{
	public const int DefaultChancePercent = 40;

	public static bool Drops(int chancePercent, Func<double> unit)
	{
		if (chancePercent < 100)
		{
			if (chancePercent > 0)
			{
				return unit() * 100.0 < (double)chancePercent;
			}
			return false;
		}
		return true;
	}

	public static int? Pick(IReadOnlyList<int> pool, Func<double> unit)
	{
		if (pool.Count != 0)
		{
			return pool[Math.Min((int)(unit() * (double)pool.Count), pool.Count - 1)];
		}
		return null;
	}
}
