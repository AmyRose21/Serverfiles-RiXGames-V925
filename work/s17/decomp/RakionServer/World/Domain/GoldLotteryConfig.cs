using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record GoldLotteryConfig(EventSwitch Switch, int ChancePercent, int Gold) : IEventSwitchConfig
{
	public const int MaxGold = 10000000;

	public static readonly GoldLotteryConfig Off = new GoldLotteryConfig(EventSwitch.Off, 0, 0);

	[CompilerGenerated]
	private GoldLotteryConfig(GoldLotteryConfig original)
	{
		Switch = original.Switch;
		ChancePercent = original.ChancePercent;
		Gold = original.Gold;
	}
}
