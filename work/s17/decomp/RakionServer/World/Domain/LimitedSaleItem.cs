namespace RakionServer.World.Domain;

public readonly record struct LimitedSaleItem(ushort ItemId, int Price, ushort Remaining, byte Currency);
