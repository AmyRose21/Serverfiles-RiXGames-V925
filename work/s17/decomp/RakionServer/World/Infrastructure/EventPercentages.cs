using System.Runtime.CompilerServices;

namespace RakionServer.World.Infrastructure;

public sealed record EventPercentages(double? HotTimeExp, double? HotTimeGold, int? DiscountPercent, int? GoldLotteryChance, int? RoundCreatureChance, int? ChristmasChance, byte? DiscountCategory = null, byte? OnePlusOneCategory = null, int? LetterDropChance = null, int? BossBoxChance = null)
{
	public static readonly EventPercentages None = new EventPercentages(null, null, null, null, null, null);

	[CompilerGenerated]
	private EventPercentages(EventPercentages original)
	{
		HotTimeExp = original.HotTimeExp;
		HotTimeGold = original.HotTimeGold;
		DiscountPercent = original.DiscountPercent;
		GoldLotteryChance = original.GoldLotteryChance;
		RoundCreatureChance = original.RoundCreatureChance;
		ChristmasChance = original.ChristmasChance;
		DiscountCategory = original.DiscountCategory;
		OnePlusOneCategory = original.OnePlusOneCategory;
		LetterDropChance = original.LetterDropChance;
		BossBoxChance = original.BossBoxChance;
	}
}
