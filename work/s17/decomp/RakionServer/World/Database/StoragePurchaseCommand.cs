using System.Collections.Generic;

namespace RakionServer.World.Database;

public sealed record StoragePurchaseCommand(int UserId, string AccountId, int CharacterId, byte CharacterClass, int CatalogItemId, bool PayGold, int BasePrice, int StorageCapacity, CharacterPayment Payment, IReadOnlyList<StorageGrant> Grants, LimitedSaleClaim? LimitedSale = null)
{
	public bool RealCashOnly => LimitedSale != null;
}
