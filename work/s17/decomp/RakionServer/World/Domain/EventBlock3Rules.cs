using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public static class EventBlock3Rules
{
	public const string ReturnKey = "devolucion";

	public const string SpendKey = "consumo";

	public const int RankingMarginMinutes = 4;

	public static bool CashReturnRunning(CashReturnConfig config, DateTime now)
	{
		if (config.Switch.Active)
		{
			DateTime? start = config.Start;
			if (start.HasValue)
			{
				DateTime valueOrDefault = start.GetValueOrDefault();
				start = config.End;
				if (start.HasValue)
				{
					DateTime valueOrDefault2 = start.GetValueOrDefault();
					if (now >= valueOrDefault)
					{
						return now < valueOrDefault2;
					}
				}
			}
		}
		return false;
	}

	public static bool CashReturnShown(CashReturnConfig config, DateTime now)
	{
		if (config.Switch.Active)
		{
			DateTime? start = config.Start;
			if (start.HasValue)
			{
				DateTime valueOrDefault = start.GetValueOrDefault();
				start = config.End;
				if (start.HasValue)
				{
					DateTime valueOrDefault2 = start.GetValueOrDefault();
					if (now >= valueOrDefault)
					{
						return now < valueOrDefault2.AddDays(config.WinnersNoticeDays);
					}
				}
			}
		}
		return false;
	}

	public static bool CashReturnDue(CashReturnConfig config, DateTime now)
	{
		if (config.Switch.Active)
		{
			DateTime? end = config.End;
			if (end.HasValue)
			{
				DateTime valueOrDefault = end.GetValueOrDefault();
				if (now >= valueOrDefault)
				{
					return config.Cycle.Length > 0;
				}
			}
		}
		return false;
	}

	public static uint DurationMinutes(CashReturnConfig config)
	{
		DateTime? start = config.Start;
		if (start.HasValue)
		{
			DateTime valueOrDefault = start.GetValueOrDefault();
			start = config.End;
			if (start.HasValue)
			{
				DateTime valueOrDefault2 = start.GetValueOrDefault();
				return (uint)Math.Max(0.0, (valueOrDefault2 - valueOrDefault).TotalMinutes);
			}
		}
		return 0u;
	}

	public static int Refund(long spent, int percent)
	{
		return (int)Math.Min(2147483647L, Math.Max(0L, spent) * percent / 100);
	}

	public static IReadOnlyList<CashReturnWinner> Winners(CashReturnConfig config, IEnumerable<(int UserId, string Name, long Spent)> ranking)
	{
		CashReturnConfig config2 = config;
		return ranking.Where<(int, string, long)>(((int UserId, string Name, long Spent) row) => row.Spent > 0).Take(config2.RefundPercents.Count).Select<(int, string, long), CashReturnWinner>(((int UserId, string Name, long Spent) row, int index) => new CashReturnWinner(index + 1, row.UserId, row.Name, row.Spent, Refund(row.Spent, config2.RefundPercents[index])))
			.ToList();
	}

	public static IReadOnlyList<int> GoalsReached(CashSpendConfig config, long before, long after)
	{
		return (from goal in config.Goals
			where before < goal.Cash && goal.Cash <= after
			select goal.Gift).ToList();
	}

	public static bool NthWins(NthPurchaseConfig config, long count)
	{
		if (count > 0)
		{
			if (!config.Purchases.Contains((int)Math.Min(count, 2147483647L)))
			{
				if (config.Every > 0)
				{
					return count % config.Every == 0;
				}
				return false;
			}
			return true;
		}
		return false;
	}

	public static DateTime SwitchEnd(EventSwitch eventSwitch, DateTime now, TimeSpan horizon)
	{
		if (!eventSwitch.IsOn(now))
		{
			return now;
		}
		DateTime dateTime = now + horizon;
		if (eventSwitch.Windows.Count == 0)
		{
			return dateTime;
		}
		DateTime dateTime2 = new DateTime(now.Year, now.Month, now.Day, now.Hour, now.Minute, 0, now.Kind).AddMinutes(1.0);
		while (dateTime2 < dateTime)
		{
			if (!eventSwitch.IsOn(dateTime2))
			{
				return dateTime2;
			}
			dateTime2 = dateTime2.AddMinutes(1.0);
		}
		return dateTime;
	}

	public static PremiumPackDefinition? FindPack(PremiumPackConfig config, int id, int itemId)
	{
		return config.Packs.FirstOrDefault((PremiumPackDefinition pack) => pack.Id == id && pack.ItemId == itemId);
	}

	public static bool PremiumDeliveryDue(PremiumPackDefinition pack, DateTime ends, int lastDay, int today, DateTime now)
	{
		if (pack.Daily && now < ends)
		{
			return lastDay < today;
		}
		return false;
	}

	public static int GiftLimit(PremiumGift gift, long nowMarker)
	{
		checked
		{
			if (gift.Hours > 0)
			{
				return (int)(nowMarker + unchecked((long)gift.Hours) * 60L);
			}
			return 0;
		}
	}

	private static string? Gift(int id, string name)
	{
		if (id >= 0)
		{
			return null;
		}
		return name + ": los regalos son ids positivos";
	}

	private static string? Cycle(string cycle, bool active, string name)
	{
		if (cycle.Length <= 32)
		{
			if (!active || cycle.Length != 0)
			{
				return null;
			}
			return name + ": falta 'ciclo'";
		}
		return name + ": 'ciclo' admite 32 caracteres";
	}

	public static string? Validate(CashReturnConfig config)
	{
		if (config.Switch.Windows.Count > 0)
		{
			return "devolución de cash: usa 'inicio' y 'fin', no 'ventanas'";
		}
		string text = Cycle(config.Cycle, config.Switch.Active, "devolución de cash");
		if (text != null)
		{
			return text;
		}
		if (config.Switch.Active && (!config.Start.HasValue || !config.End.HasValue))
		{
			return "devolución de cash: faltan 'inicio' y 'fin'";
		}
		DateTime? start = config.Start;
		if (start.HasValue)
		{
			DateTime valueOrDefault = start.GetValueOrDefault();
			start = config.End;
			if (start.HasValue)
			{
				DateTime valueOrDefault2 = start.GetValueOrDefault();
				if (valueOrDefault2 <= valueOrDefault)
				{
					return "devolución de cash: 'fin' debe ser posterior a 'inicio'";
				}
			}
		}
		if (config.RefundPercents.Count > 10)
		{
			return $"{"devolución de cash"}: como mucho {10} puestos en 'devolucion'";
		}
		if (config.RefundPercents.Any((int p) => (p < 1 || p > 100) ? true : false))
		{
			return "devolución de cash: cada % de 'devolucion' va de 1 a 100";
		}
		if (config.Switch.Active && config.RefundPercents.Count == 0)
		{
			return "devolución de cash: falta al menos un % en 'devolucion'";
		}
		int rankingSize = config.RankingSize;
		if ((rankingSize < 1 || rankingSize > 50) ? true : false)
		{
			return "devolución de cash: 'clasificacion' debe estar entre 1 y 50";
		}
		rankingSize = config.WinnersNoticeDays;
		if ((rankingSize >= 0 && rankingSize <= 60) || 1 == 0)
		{
			return null;
		}
		return "devolución de cash: 'avisoGanadoresDias' debe estar entre 0 y 60";
	}

	public static string? Validate(CashSpendConfig config)
	{
		string text = Cycle(config.Cycle, config.Switch.Active, "consumo de cash");
		if (text != null)
		{
			return text;
		}
		if (config.Switch.Active && config.Goals.Count == 0)
		{
			return "consumo de cash: falta al menos una meta en 'metas'";
		}
		if (config.Goals.Any((CashGoal goal) => goal.Cash <= 0 || goal.Gift <= 0))
		{
			return "consumo de cash: cada meta lleva 'cash' y 'regalo' positivos";
		}
		if ((from goal in config.Goals
			group goal by goal.Cash).Any((IGrouping<int, CashGoal> group) => group.Count() > 1))
		{
			return "consumo de cash: hay metas con el mismo 'cash'";
		}
		return EventSwitchRules.Validate(config.Switch, "consumo de cash");
	}

	public static string? Validate(NthPurchaseConfig config)
	{
		string text = Cycle(config.Cycle, config.Switch.Active, "compra N-ésima");
		if (text != null)
		{
			return text;
		}
		if (config.Every < 0 || config.Purchases.Any((int n) => n <= 0))
		{
			return "compra N-ésima: 'cada' y 'compras' son números positivos";
		}
		if (config.Switch.Active && config.Every == 0 && config.Purchases.Count == 0)
		{
			return "compra N-ésima: falta 'cada' o 'compras'";
		}
		if (config.Switch.Active && config.Gift <= 0)
		{
			return "compra N-ésima: falta 'regalo'";
		}
		return Gift(config.Gift, "compra N-ésima") ?? EventSwitchRules.Validate(config.Switch, "compra N-ésima");
	}

	public static string? Validate(Enchant20Config config)
	{
		return EventSwitchRules.Validate(config.Switch, "encantar +20");
	}

	public static string? Validate(PremiumPackConfig config)
	{
		foreach (PremiumPackDefinition pack in config.Packs)
		{
			int id = pack.Id;
			if ((id < 0 || id > 4) ? true : false)
			{
				return $"{"premium pack"}: 'id' va de 0 a {4}";
			}
			bool flag = pack.ItemId <= 0;
			if (!flag)
			{
				id = pack.Days;
				bool flag2 = ((id < 1 || id > 3650) ? true : false);
				flag = flag2;
			}
			if (flag)
			{
				return $"{"premium pack"} {pack.Id}: 'objeto' positivo y 'dias' entre 1 y 3650";
			}
			if (pack.Gifts.Count == 0 || pack.Gifts.Any((PremiumGift g) => g.ItemId <= 0 || g.Hours < 0))
			{
				return $"{"premium pack"} {pack.Id}: los 'regalos' llevan 'objeto' positivo y 'horas' ≥ 0";
			}
		}
		if ((from pack in config.Packs
			group pack by pack.Id).Any((IGrouping<int, PremiumPackDefinition> group) => group.Count() > 1))
		{
			return "premium pack: hay ids repetidos";
		}
		if (config.Switch.Active && config.Packs.Count == 0)
		{
			return "premium pack: falta al menos un paquete";
		}
		return EventSwitchRules.Validate(config.Switch, "premium pack");
	}
}
