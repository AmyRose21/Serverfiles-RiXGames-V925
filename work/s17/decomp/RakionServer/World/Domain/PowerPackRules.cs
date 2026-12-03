using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class PowerPackRules
{
	public const int PurchaseProduct = 10016;

	public const int ExtendProduct = 10017;

	public const int Price = 4000;

	public const int DurationDays = 30;

	public const int MaxAdvanceDays = 180;

	public const int Necklace = 19039;

	public static readonly IReadOnlyList<int> DailyGifts = new global::_003C_003Ez__ReadOnlyArray<int>(new int[4] { 12281, 12204, 12261, 12291 });

	public static int Product(bool extend)
	{
		if (!extend)
		{
			return 10016;
		}
		return 10017;
	}

	public static bool IsActive(DateTime? ends, DateTime now)
	{
		if (ends.HasValue)
		{
			DateTime valueOrDefault = ends.GetValueOrDefault();
			return valueOrDefault > now;
		}
		return false;
	}

	public static DateTime NextEnd(DateTime? ends, DateTime now)
	{
		return (IsActive(ends, now) ? ends.Value : now).AddDays(30.0);
	}

	public static bool ExceedsAdvance(DateTime nextEnd, DateTime now)
	{
		return nextEnd > now.AddDays(180.0);
	}

	public static bool GiftDue(DateTime? ends, int lastDay, int today, DateTime now)
	{
		if (IsActive(ends, now))
		{
			return lastDay < today;
		}
		return false;
	}
}
