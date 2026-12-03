using System;
using RakionServer.World.Database;

namespace RakionServer.World.Domain;

public static class PurchaseQuantityRules
{
	public const int MaxBulkQuantity = 120;

	public static int Units(ItemDef item, byte requested)
	{
		if (!item.BulkPurchase)
		{
			return 1;
		}
		return Math.Clamp((int)requested, 1, 120);
	}
}
