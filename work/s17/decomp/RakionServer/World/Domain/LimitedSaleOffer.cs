namespace RakionServer.World.Domain;

public sealed record LimitedSaleOffer(ushort ItemId, int Price, int Quantity);
