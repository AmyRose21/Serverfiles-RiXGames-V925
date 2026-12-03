using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record SaleEventConfig(EventSwitch Switch, byte Percent, uint TypeMask, byte Category) : IEventSwitchConfig
{
	public const byte CategoryCash = 0;

	public const byte CategoryGold = 1;

	public const byte CategoryBoth = 2;

	public static readonly SaleEventConfig Off = new SaleEventConfig(EventSwitch.Off, 0, 0u, 0);

	[CompilerGenerated]
	private SaleEventConfig(SaleEventConfig original)
	{
		Switch = original.Switch;
		Percent = original.Percent;
		TypeMask = original.TypeMask;
		Category = original.Category;
	}
}
