using System;

namespace RakionServer.World.Database;

public sealed class PuConfig
{
	public int Price = 8000;

	public int RenewalPrice = 6000;

	public int BonusPoints = 5;

	public int DurationDays = 30;

	public double ExpMult = 1.5;

	public double GoldMult = 1.0;

	public bool PromoActive;

	public double PromoExpMult = 2.0;

	public double PromoGoldMult = 1.0;

	public DateTime? PromoStart;

	public DateTime? PromoEnd;

	public bool PromoNow(DateTime now)
	{
		if (PromoActive)
		{
			DateTime? promoStart = PromoStart;
			if (promoStart.HasValue)
			{
				DateTime value = now;
				promoStart = PromoStart;
				if (!(value >= promoStart))
				{
					goto IL_0070;
				}
			}
			promoStart = PromoEnd;
			if (promoStart.HasValue)
			{
				DateTime value = now;
				promoStart = PromoEnd;
				return value <= promoStart;
			}
			return true;
		}
		goto IL_0070;
		IL_0070:
		return false;
	}

	public double EffectiveExpMult(DateTime now)
	{
		if (!PromoNow(now))
		{
			return ExpMult;
		}
		return PromoExpMult;
	}

	public double EffectiveGoldMult(DateTime now)
	{
		if (!PromoNow(now))
		{
			return GoldMult;
		}
		return PromoGoldMult;
	}
}
