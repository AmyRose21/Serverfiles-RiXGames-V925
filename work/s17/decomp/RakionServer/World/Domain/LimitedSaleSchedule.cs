using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public sealed record LimitedSaleSchedule(DateTime Start, DateTime End, IReadOnlyList<LimitedSaleOffer> Offers)
{
	public bool IsOpen(DateTime now)
	{
		if (now >= Start)
		{
			return now < End;
		}
		return false;
	}

	public LimitedSaleOffer? Find(int itemId)
	{
		return Offers.FirstOrDefault((LimitedSaleOffer o) => o.ItemId == itemId);
	}
}
