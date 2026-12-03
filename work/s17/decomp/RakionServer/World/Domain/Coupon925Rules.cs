using System;

namespace RakionServer.World.Domain;

public static class Coupon925Rules
{
	public static int? DiscountPercent(int itemId)
	{
		return itemId switch
		{
			10166 => 5, 
			10167 => 10, 
			10168 => 20, 
			10169 => 30, 
			10182 => 70, 
			10241 => 50, 
			_ => null, 
		};
	}

	public static bool IsCoupon(int itemId)
	{
		return DiscountPercent(itemId).HasValue;
	}

	public static CharacterEconomyRules.CouponQuote Apply(int baseCost, int discountPercent)
	{
		if (baseCost < 0)
		{
			throw new ArgumentOutOfRangeException("baseCost");
		}
		if ((discountPercent < 0 || discountPercent > 100) ? true : false)
		{
			throw new ArgumentOutOfRangeException("discountPercent");
		}
		int num = baseCost * (100 - discountPercent) / 100;
		return new CharacterEconomyRules.CouponQuote(num, baseCost - num);
	}
}
