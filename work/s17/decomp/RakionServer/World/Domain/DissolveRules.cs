using System;

namespace RakionServer.World.Domain;

public static class DissolveRules
{
	public const ushort GaugeMax = 100;

	private const int MaxEquipmentLevel = 20;

	public static int PointsFor(int itemId, int level)
	{
		if (RecordLevel925.IsCreature(itemId))
		{
			int num = Math.Clamp(level, 0, 99);
			return 10 + num * num / 8;
		}
		int num2 = Math.Clamp(level, 0, 20);
		return 10 + num2 * num2 / 2;
	}

	public static RefineState Add(RefineState state, int points)
	{
		int num = state.Points + Math.Max(0, points);
		return state with
		{
			Points = num % 100,
			Rolls = state.Rolls + num / 100
		};
	}
}
