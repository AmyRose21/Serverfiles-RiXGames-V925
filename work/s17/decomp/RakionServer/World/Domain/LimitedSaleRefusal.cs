namespace RakionServer.World.Domain;

public enum LimitedSaleRefusal : byte
{
	None = 0,
	Invalid = 3,
	SoldOut = 8,
	NotOnSale = 11,
	Ended = 12
}
