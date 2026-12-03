using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public static class CreatureComboRules
{
	public const int Slots = 3;

	public static readonly CreatureComboConfig Default = new CreatureComboConfig(new global::_003C_003Ez__ReadOnlyArray<int>(new int[3] { 8000, 8012, 8014 }), new global::_003C_003Ez__ReadOnlyArray<StageJewelryBonus.Percent>(new StageJewelryBonus.Percent[3]
	{
		new StageJewelryBonus.Percent(25, 0),
		new StageJewelryBonus.Percent(50, 25),
		new StageJewelryBonus.Percent(100, 50)
	}), null);

	public const string DefaultCompleteNotice = "Creature Combo complete! +{exp}% EXP, +{oro}% Gold";

	public static string? Validate(CreatureComboConfig config)
	{
		if (config.Creatures.Count != 3 || config.Creatures.Any((int id) => (id <= 0 || id > 65535) ? true : false) || config.Creatures.Distinct().Count() != 3)
		{
			return $"'criaturas' debe tener {3} ids de objeto distintos";
		}
		if (config.Tiers.Count != 3 || config.Tiers.Any((StageJewelryBonus.Percent tier) => tier.Exp < 0 || tier.Gold < 0 || tier.Exp > 65535 || tier.Gold > 65535))
		{
			return $"'bonos' debe tener {3} tramos con exp y oro entre 0 y {65535}";
		}
		string completeNotice = config.CompleteNotice;
		if (completeNotice != null && completeNotice.Length > 100)
		{
			return "'avisoCompleto' admite hasta 100 letras";
		}
		CreatureComboGift gift = config.Gift;
		bool flag = (object)gift != null;
		if (flag)
		{
			int length = gift.Id.Length;
			bool flag2 = ((length > 64 || length == 0) ? true : false);
			flag = flag2 || gift.Items.Any((int id) => id <= 0) || gift.Notice.Length > 100;
		}
		if (flag)
		{
			return "'regalo' necesita un id de 1..64 letras, objetos > 0 y un aviso de hasta 100 letras";
		}
		return null;
	}

	public static int Count(CreatureComboConfig config, IEnumerable<int> equippedCreatureIds)
	{
		IEnumerable<int> equippedCreatureIds2 = equippedCreatureIds;
		return config.Creatures.Count((int member) => equippedCreatureIds2.Contains(member));
	}

	public static bool Complete(CreatureComboConfig config, IEnumerable<int> equippedCreatureIds)
	{
		return Count(config, equippedCreatureIds) == 3;
	}

	public static bool JustCompleted(int previousCount, int count)
	{
		if (previousCount >= 0 && previousCount < 3)
		{
			return count == 3;
		}
		return false;
	}

	public static string? CompleteNotice(CreatureComboConfig config)
	{
		string text = config.CompleteNotice ?? "Creature Combo complete! +{exp}% EXP, +{oro}% Gold";
		if (text.Length == 0)
		{
			return null;
		}
		StageJewelryBonus.Percent percent = Percent(config, 3);
		return text.Replace("{exp}", percent.Exp.ToString()).Replace("{oro}", percent.Gold.ToString());
	}

	public static StageJewelryBonus.Percent Percent(CreatureComboConfig config, int creatures)
	{
		if (creatures > 0)
		{
			return config.Tiers[Math.Min(creatures, 3) - 1];
		}
		return new StageJewelryBonus.Percent(0, 0);
	}
}
