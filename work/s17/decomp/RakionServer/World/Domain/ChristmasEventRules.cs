using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public static class ChristmasEventRules
{
	public const int CreatureWordBase = 8000;

	public static string? Validate(ChristmasEventConfig config)
	{
		if (config.CreatureId < 0 || 8000 + config.CreatureId > 65535)
		{
			return "criatura: id de creaturelist.txt (0..57535)";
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
		if (config.Active && config.Markers.Count == 0)
		{
			return "activo necesita al menos un marcador";
		}
		if (config.Active && config.Gifts.All((ChristmasGift gift) => gift.Weight == 0))
		{
			return "activo necesita un regalo con peso";
		}
		return null;
	}

	public static ChristmasSpawn? Spawn(ChristmasEventConfig config, byte mode, Func<double> unit)
	{
		if (!config.Active || !config.Modes.Contains(mode) || config.Markers.Count == 0)
		{
			return null;
		}
		if (unit() * 100.0 >= (double)config.SpawnChance)
		{
			return null;
		}
		int index = Math.Min(config.Markers.Count - 1, (int)(unit() * (double)config.Markers.Count));
		return new ChristmasSpawn(config.Markers[index], (ushort)(8000 + config.CreatureId));
	}

	public static ChristmasGift? RollGift(ChristmasEventConfig config, Func<double> unit)
	{
		return RollGift(config.Gifts, unit);
	}

	public static ChristmasGift? RollGift(IReadOnlyList<ChristmasGift> gifts, Func<double> unit)
	{
		int num = gifts.Sum((ChristmasGift gift) => Math.Max(0, gift.Weight));
		if (num <= 0)
		{
			return null;
		}
		double num2 = Math.Min(unit(), 0.999999999) * (double)num;
		foreach (ChristmasGift gift in gifts)
		{
			num2 -= (double)Math.Max(0, gift.Weight);
			if (num2 < 0.0)
			{
				return gift;
			}
		}
		return gifts.Last((ChristmasGift gift) => gift.Weight > 0);
	}
}
