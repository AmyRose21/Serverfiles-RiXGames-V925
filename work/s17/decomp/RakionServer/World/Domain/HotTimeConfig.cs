using System;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record HotTimeConfig(EventSwitch Switch, double Exp, double Gold)
{
	public const double MaxMultiplier = 20.0;

	public static readonly HotTimeConfig Off = new HotTimeConfig(EventSwitch.Off, 1.0, 1.0);

	public static int BonusPercent(double multiplier)
	{
		return (int)Math.Round((Math.Max(1.0, multiplier) - 1.0) * 100.0);
	}

	[CompilerGenerated]
	private HotTimeConfig(HotTimeConfig original)
	{
		Switch = original.Switch;
		Exp = original.Exp;
		Gold = original.Gold;
	}
}
