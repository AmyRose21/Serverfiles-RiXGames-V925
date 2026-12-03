using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public static class RoundCreatureRules
{
	public static string? Validate(RoundCreatureEventConfig config)
	{
		if (config.Creatures.Any((RoundCreatureOption creature) => creature.CreatureId < 0 || 8000 + creature.CreatureId > 65535 || creature.Weight < 0))
		{
			return "criaturas: id de creaturelist.txt (0..57535) y peso >= 0";
		}
		int spawnChance = config.SpawnChance;
		if ((spawnChance < 0 || spawnChance > 100) ? true : false)
		{
			return "probabilidadRonda 0..100";
		}
		if (config.Modes.Any((byte mode) => (mode < 1 || mode > 4) ? true : false))
		{
			return "modos entre 1 (Golem) y 4 (Boss)";
		}
		if (config.Gifts.Any(delegate(ChristmasGift gift)
		{
			int itemId = gift.ItemId;
			return ((itemId <= 0 || itemId > 65535) ? true : false) || gift.Weight < 0;
		}))
		{
			return "regalos: item 1..65535 y peso >= 0";
		}
		if (!config.Active)
		{
			return null;
		}
		if (config.Markers.Count == 0)
		{
			return "activo necesita al menos un marcador";
		}
		if (config.Creatures.All((RoundCreatureOption creature) => creature.Weight == 0))
		{
			return "activo necesita una criatura con peso";
		}
		if (config.Gifts.All((ChristmasGift gift) => gift.Weight == 0))
		{
			return "activo necesita un regalo con peso";
		}
		return null;
	}

	public static ChristmasSpawn? Spawn(RoundCreatureEventConfig config, byte mode, Func<double> unit)
	{
		if (!config.Active || !config.Modes.Contains(mode) || config.Markers.Count == 0)
		{
			return null;
		}
		if (unit() * 100.0 >= (double)config.SpawnChance)
		{
			return null;
		}
		RoundCreatureOption roundCreatureOption = PickCreature(config.Creatures, unit());
		if ((object)roundCreatureOption == null)
		{
			return null;
		}
		int index = Math.Min(config.Markers.Count - 1, (int)(unit() * (double)config.Markers.Count));
		return new ChristmasSpawn(config.Markers[index], (ushort)(8000 + roundCreatureOption.CreatureId));
	}

	private static RoundCreatureOption? PickCreature(IReadOnlyList<RoundCreatureOption> creatures, double unit)
	{
		int num = creatures.Sum((RoundCreatureOption creature) => Math.Max(0, creature.Weight));
		if (num <= 0)
		{
			return null;
		}
		double num2 = Math.Min(unit, 0.999999999) * (double)num;
		foreach (RoundCreatureOption creature in creatures)
		{
			num2 -= (double)Math.Max(0, creature.Weight);
			if (num2 < 0.0)
			{
				return creature;
			}
		}
		return creatures.Last((RoundCreatureOption creature) => creature.Weight > 0);
	}
}
