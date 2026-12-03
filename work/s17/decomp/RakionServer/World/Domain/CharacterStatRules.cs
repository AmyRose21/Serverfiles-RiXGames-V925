using System;

namespace RakionServer.World.Domain;

public static class CharacterStatRules
{
	public readonly record struct AllocationPlan(int Applied, int LevelPoints, int PowerPoints, int BuffPoints = 0, int FromBuff = 0);

	public const ushort BaseAllocationLimit = 150;

	public const ushort ExtendedAllocationLimit = 150;

	public const int StatExtensionProduct = 10105;

	public const int StatExtensionMinutes = 10080;

	public const int MaxAllocationPerOperation = 99;

	public static bool IsStatExtensionActive(long expiryMarker, long nowMarker)
	{
		return expiryMarker > nowMarker;
	}

	public static ushort AllocationLimit(bool statExtensionActive)
	{
		if (!statExtensionActive)
		{
			return 150;
		}
		return 150;
	}

	public static AllocationPlan PlanAllocation(int currentStat, int limit, int levelPoints, int powerPoints, int requested, int buffPoints = 0)
	{
		int val = Math.Clamp(requested, 1, 99);
		int val2 = Math.Max(0, limit - currentStat);
		int num = Math.Max(0, buffPoints);
		int val3 = num + Math.Max(0, levelPoints) + Math.Max(0, powerPoints);
		int num2 = Math.Min(val, Math.Min(val2, val3));
		int num3 = Math.Min(num2, num);
		int num4 = Math.Min(num2 - num3, Math.Max(0, levelPoints));
		int num5 = num2 - num3 - num4;
		return new AllocationPlan(num2, levelPoints - num4, powerPoints - num5, buffPoints - num3, num3);
	}

	public static long ExtendStatExtension(long currentExpiry, long nowMarker)
	{
		return Math.Max(currentExpiry, nowMarker) + 10080;
	}
}
