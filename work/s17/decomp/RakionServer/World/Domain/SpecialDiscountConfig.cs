using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record SpecialDiscountConfig(EventSwitch Switch, int DailyLimit) : IEventSwitchConfig
{
	public static readonly SpecialDiscountConfig Off = new SpecialDiscountConfig(EventSwitch.Off, 1);

	[CompilerGenerated]
	private SpecialDiscountConfig(SpecialDiscountConfig original)
	{
		Switch = original.Switch;
		DailyLimit = original.DailyLimit;
	}
}
