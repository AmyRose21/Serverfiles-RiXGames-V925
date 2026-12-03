namespace RakionServer.World.Database;

public sealed record StoragePurchaseIntent(int ItemId, bool PayGold, int BasePrice, byte PaymentType, ushort PaymentValue, int Quantity = 1, LimitedSaleClaim? LimitedSale = null);
