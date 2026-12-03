namespace RakionServer.World.Database;

public sealed record StorageSaleCommand(int UserId, int CharacterId, int RowId, int ItemId, int Cell, bool RemoveStack, int GoldCredit);
