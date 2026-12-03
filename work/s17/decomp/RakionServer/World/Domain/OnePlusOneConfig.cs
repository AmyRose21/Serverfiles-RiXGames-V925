using System.Collections.Generic;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record OnePlusOneConfig(EventSwitch Switch, IReadOnlySet<int> Items)
{
	public static readonly OnePlusOneConfig Off = new OnePlusOneConfig(EventSwitch.Off, new HashSet<int>());

	[CompilerGenerated]
	private OnePlusOneConfig(OnePlusOneConfig original)
	{
		Switch = original.Switch;
		Items = original.Items;
	}
}
