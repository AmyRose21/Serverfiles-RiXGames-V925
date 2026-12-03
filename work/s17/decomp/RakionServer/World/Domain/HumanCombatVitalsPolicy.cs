using System;

namespace RakionServer.World.Domain;

public static class HumanCombatVitalsPolicy
{
	private const int BaseVital = 100;

	private const int MaximumVital = 5000;

	public static HumanCombatMaximums Resolve(byte level, int allocatedEnergy, int allocatedArmor)
	{
		int hp = ResolveVital(level, allocatedEnergy);
		int ap = ResolveVital(level, allocatedArmor);
		return new HumanCombatMaximums(hp, ap);
	}

	private static int ResolveVital(byte level, int allocated)
	{
		return Math.Clamp(100 + level + allocated, 100, 5000);
	}
}
