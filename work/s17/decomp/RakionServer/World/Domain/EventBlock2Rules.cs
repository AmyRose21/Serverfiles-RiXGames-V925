using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public static class EventBlock2Rules
{
	public static int Day(DateTime now)
	{
		return now.Year * 10000 + now.Month * 100 + now.Day;
	}

	public static PlayRewardState Today(PlayRewardState state, int today)
	{
		if (state.Day != today)
		{
			return new PlayRewardState(today, 0, 0);
		}
		return state;
	}

	public static (PlayRewardState State, bool Gift) Advance(PlayRewardState state, PlayRewardConfig config, int today)
	{
		state = Today(state, today);
		if (state.Given >= config.DailyMax)
		{
			return (State: state, Gift: false);
		}
		int num = state.Played + 1;
		if (num < config.RoundsNeeded)
		{
			return (State: state with
			{
				Played = num
			}, Gift: false);
		}
		return (State: new PlayRewardState(today, 0, state.Given + 1), Gift: true);
	}

	public static int PlayRewardGift(PlayRewardConfig config, int given)
	{
		if (config.Gifts.Count != 0 && given > 0)
		{
			return config.Gifts[(given - 1) % config.Gifts.Count];
		}
		return 0;
	}

	public static (AttendanceState State, int Slot)? Stamp(AttendanceState state, AttendanceConfig config, int today)
	{
		if (config.Cycle.Length == 0)
		{
			return null;
		}
		if (state.Cycle != config.Cycle)
		{
			state = new AttendanceState(config.Cycle, 0, 0);
		}
		if (state.LastDay == today || state.Stamps >= 8)
		{
			return null;
		}
		return (new AttendanceState(config.Cycle, state.Stamps + 1, today), state.Stamps);
	}

	public static int GiftFor(AttendanceConfig config, int slot)
	{
		if (slot < 0 || slot >= config.Gifts.Count)
		{
			return 0;
		}
		return config.Gifts[slot];
	}

	public static int? SpecialPrice(IReadOnlyList<SpecialDiscountDefinition> list, int itemId, bool paysGold)
	{
		SpecialDiscountDefinition specialDiscountDefinition = list.FirstOrDefault((SpecialDiscountDefinition r) => r.ItemId == itemId);
		if (specialDiscountDefinition == null || specialDiscountDefinition.BuyType > 1 || specialDiscountDefinition.BuyType == 1 != paysGold)
		{
			return null;
		}
		return specialDiscountDefinition.Price;
	}

	public static bool SaleApplies(SaleEventConfig config, byte shop, byte type)
	{
		if (config.Category switch
		{
			0 => shop == 2, 
			1 => shop == 1, 
			2 => true, 
			_ => false, 
		} && type < 32)
		{
			return (config.TypeMask & (uint)(1 << (int)type)) != 0;
		}
		return false;
	}

	public static int SalePrice(int price, byte percent)
	{
		return (int)Math.Floor((double)price * ((double)(100 - Math.Min((int)percent, 100)) / 100.0) + 0.5);
	}

	public static uint TypeMask(IReadOnlyCollection<int> types)
	{
		if (types.Count != 0)
		{
			return types.Aggregate(0u, (uint mask, int type) => mask | (uint)(1 << type));
		}
		return uint.MaxValue;
	}

	public static bool WinsGold(GoldLotteryConfig config, int roll0to99)
	{
		return roll0to99 < config.ChancePercent;
	}

	private static string? Gifts(IEnumerable<int> gifts, string name)
	{
		if (!gifts.Any((int id) => id <= 0))
		{
			return null;
		}
		return name + ": los regalos son ids positivos";
	}

	public static string? Validate(PlayRewardConfig config)
	{
		int roundsNeeded = config.RoundsNeeded;
		if ((roundsNeeded < 1 || roundsNeeded > 255) ? true : false)
		{
			return "play reward: 'partidasNecesarias' debe estar entre 1 y 255";
		}
		int dailyMax = config.DailyMax;
		bool flag = ((dailyMax < 1 || dailyMax > 255) ? true : false);
		return flag ? "play reward: 'maximoDiario' debe estar entre 1 y 255" : ((config.Switch.Active && config.Gifts.Count == 0) ? "play reward: falta al menos un id en 'regalos'" : (Gifts(config.Gifts, "play reward") ?? EventSwitchRules.Validate(config.Switch, "play reward")));
	}

	public static string? Validate(AttendanceConfig config)
	{
		object obj;
		if (config.Gifts.Count <= 8)
		{
			if (config.Cycle.Length > 32)
			{
				return "asistencia: 'ciclo' admite 32 caracteres";
			}
			if (config.Switch.Active && config.Cycle.Length == 0)
			{
				return "asistencia: falta 'ciclo'";
			}
			if (config.Switch.Active && config.Gifts.Count == 0)
			{
				return "asistencia: falta al menos un id en 'regalos'";
			}
			obj = Gifts(config.Gifts, "asistencia");
			if (obj == null)
			{
				return EventSwitchRules.Validate(config.Switch, "asistencia");
			}
		}
		else
		{
			obj = $"asistencia: como mucho {8} regalos";
		}
		return (string?)obj;
	}

	public static string? Validate(SpecialDiscountConfig config)
	{
		int dailyLimit = config.DailyLimit;
		if ((dailyLimit >= 1 && dailyLimit <= 255) || 1 == 0)
		{
			return EventSwitchRules.Validate(config.Switch, "descuento especial");
		}
		return "descuento especial: 'limiteDiario' debe estar entre 1 y 255";
	}

	public static string? Validate(SaleEventConfig config)
	{
		byte percent = config.Percent;
		if ((percent >= 1 && percent <= 99) || 1 == 0)
		{
			if (config.Category <= 2)
			{
				return EventSwitchRules.Validate(config.Switch, "descuento por horario");
			}
			return "descuento por horario: 'categoria' es cash, oro o ambos";
		}
		return "descuento por horario: 'porcentaje' debe estar entre 1 y 99";
	}

	public static string? Validate(GoldLotteryConfig config)
	{
		int chancePercent = config.ChancePercent;
		if ((chancePercent < 0 || chancePercent > 100) ? true : false)
		{
			return "sorteo de oro: 'probabilidad' debe estar entre 0 y 100";
		}
		int gold = config.Gold;
		bool flag = ((gold < 0 || gold > 10000000) ? true : false);
		return flag ? $"sorteo de oro: 'oro' debe estar entre 0 y {10000000}" : EventSwitchRules.Validate(config.Switch, "sorteo de oro");
	}
}
