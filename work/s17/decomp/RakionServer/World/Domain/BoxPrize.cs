namespace RakionServer.World.Domain;

public sealed record BoxPrize(PrizeSource Source, int ItemId = 0, string Name = "", PrizePool Pool = PrizePool.LuckyMix, int Count = 1, int Weight = 1, byte PieceType = 0, byte Shop = 0)
{
	public static BoxPrize PieceOf(byte type, byte shop, int weight)
	{
		return new BoxPrize(PrizeSource.Piece, 0, "", PrizePool.LuckyMix, 1, weight, type, shop);
	}

	public static BoxPrize Of(int itemId, int count = 1)
	{
		return new BoxPrize(PrizeSource.Item, itemId, "", PrizePool.LuckyMix, count, 1, 0, 0);
	}

	public static BoxPrize Set(string name)
	{
		return new BoxPrize(PrizeSource.OwnClassSet, 0, name, PrizePool.LuckyMix, 1, 1, 0, 0);
	}

	public static BoxPrize RandomClassSet(string name)
	{
		return new BoxPrize(PrizeSource.AnyClassSet, 0, name, PrizePool.LuckyMix, 1, 1, 0, 0);
	}

	public static BoxPrize From(PrizePool pool, int weight = 1)
	{
		return new BoxPrize(PrizeSource.Pool, 0, "", pool, 1, weight, 0, 0);
	}
}
