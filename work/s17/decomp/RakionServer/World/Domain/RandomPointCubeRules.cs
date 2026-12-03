using System;

namespace RakionServer.World.Domain;

public static class RandomPointCubeRules
{
	public const int ItemId = 10099;

	public const int MaxPoints = 10000;

	public static int Roll(Func<double> unit)
	{
		return 1 + Math.Min(9999, (int)(10000.0 * unit()));
	}
}
