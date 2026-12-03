using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public static class LimitedSaleRules
{
	public const byte CashCurrency = 0;

	public const string PostSender = "Venta limitada";

	public const string PostNote = "Compra de la venta limitada";

	public static ushort Remaining(LimitedSaleOffer offer, int sold)
	{
		return (ushort)Math.Clamp(offer.Quantity - sold, 0, 65535);
	}

	public static LimitedSaleRefusal Check(LimitedSaleSchedule? schedule, int itemId, byte currency, byte couponFlag, DateTime now)
	{
		bool flag = couponFlag != 0;
		if (!flag)
		{
			bool flag2 = ((currency == 0 || currency == 2) ? true : false);
			flag = !flag2;
		}
		if (flag)
		{
			return LimitedSaleRefusal.Invalid;
		}
		if (schedule?.Find(itemId) == null || now < schedule.Start)
		{
			return LimitedSaleRefusal.NotOnSale;
		}
		if (!(now >= schedule.End))
		{
			return LimitedSaleRefusal.None;
		}
		return LimitedSaleRefusal.Ended;
	}

	public static bool Covers(LimitedSaleSchedule? schedule, int itemId, byte currency, byte couponFlag, DateTime now)
	{
		bool flag = couponFlag == 0;
		if (flag)
		{
			bool flag2 = ((currency == 0 || currency == 2) ? true : false);
			flag = flag2;
		}
		if (flag && schedule?.Find(itemId) != null)
		{
			return schedule.IsOpen(now);
		}
		return false;
	}

	public static IEnumerable<LimitedSaleItem> Items(LimitedSaleSchedule schedule, IReadOnlyDictionary<int, int> sold)
	{
		IReadOnlyDictionary<int, int> sold2 = sold;
		return schedule.Offers.Select((LimitedSaleOffer o) => new LimitedSaleItem(o.ItemId, o.Price, Remaining(o, sold2.GetValueOrDefault(o.ItemId)), 0));
	}

	public static uint EndMarker(DateTime end)
	{
		return checked((uint)StageLevelFreePolicy.CurrentMinuteMarker(end));
	}

	public static string? Validate(LimitedSaleSchedule schedule)
	{
		if (schedule.End <= schedule.Start)
		{
			return "el cierre debe ser posterior al inicio";
		}
		if (schedule.Offers.Count == 0)
		{
			return "no hay objetos";
		}
		if (schedule.Offers.Select((LimitedSaleOffer o) => o.ItemId).Distinct().Count() != schedule.Offers.Count)
		{
			return "hay objetos repetidos";
		}
		LimitedSaleOffer limitedSaleOffer = schedule.Offers.FirstOrDefault(delegate(LimitedSaleOffer o)
		{
			bool flag = o.ItemId == 0 || o.Price <= 0;
			if (!flag)
			{
				int quantity = o.Quantity;
				bool flag2 = ((quantity < 1 || quantity > 65535) ? true : false);
				flag = flag2;
			}
			return flag;
		});
		if (!(limitedSaleOffer == null))
		{
			return $"objeto {limitedSaleOffer.ItemId}: precio > 0 y cantidad entre 1 y {65535}";
		}
		return null;
	}
}
