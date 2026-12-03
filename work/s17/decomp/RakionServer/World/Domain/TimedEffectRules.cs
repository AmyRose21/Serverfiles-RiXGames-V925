using System;

namespace RakionServer.World.Domain;

public static class TimedEffectRules
{
	private const int Day = 1440;

	private const int UndescribedDays = 30;

	public const int PackPercent = 300;

	public const int CreatureExpPercent = 100;

	public const byte AutoEnchantGearLevel = 15;

	public const byte AutoEnchantCellLevel = 99;

	public static readonly TimedEffect[] All = new TimedEffect[6]
	{
		TimedEffect.NoLevelLimit,
		TimedEffect.AutoEnchant,
		TimedEffect.BonusPack,
		TimedEffect.ExpPack,
		TimedEffect.CreatureExpPack,
		TimedEffect.ItemRental
	};

	public static TimedEffectProduct? Product(int itemId)
	{
		return itemId switch
		{
			10104 => new TimedEffectProduct(TimedEffect.NoLevelLimit, 43200), 
			10103 => new TimedEffectProduct(TimedEffect.AutoEnchant, 43200), 
			10118 => new TimedEffectProduct(TimedEffect.BonusPack, 43200), 
			10193 => new TimedEffectProduct(TimedEffect.BonusPack, 1440), 
			10260 => new TimedEffectProduct(TimedEffect.BonusPack, 10080), 
			10125 => new TimedEffectProduct(TimedEffect.ExpPack, 43200), 
			10147 => new TimedEffectProduct(TimedEffect.CreatureExpPack, 43200), 
			10148 => new TimedEffectProduct(TimedEffect.ItemRental, 20160), 
			_ => null, 
		};
	}

	public static long Extend(long currentExpiry, long nowMarker, int minutes)
	{
		return Math.Max(currentExpiry, nowMarker) + minutes;
	}

	public static string Column(TimedEffect effect)
	{
		return effect switch
		{
			TimedEffect.NoLevelLimit => "nolevellimit", 
			TimedEffect.AutoEnchant => "autoenchant", 
			TimedEffect.BonusPack => "bonuspack", 
			TimedEffect.ExpPack => "exppack", 
			TimedEffect.CreatureExpPack => "creatureexppack", 
			_ => "itemrental", 
		};
	}

	public static StageJewelryBonus.Percent StagePercent(TimedEffects effects, long nowMarker)
	{
		bool flag = effects.IsActive(TimedEffect.BonusPack, nowMarker);
		bool flag2 = effects.IsActive(TimedEffect.ExpPack, nowMarker);
		return new StageJewelryBonus.Percent((flag ? 300 : 0) + (flag2 ? 300 : 0), flag ? 300 : 0);
	}

	public static uint CellExp(uint reported, TimedEffects effects, long nowMarker)
	{
		if (!effects.IsActive(TimedEffect.CreatureExpPack, nowMarker))
		{
			return reported;
		}
		checked
		{
			return reported + unchecked(checked(reported * 100) / 100);
		}
	}
}
