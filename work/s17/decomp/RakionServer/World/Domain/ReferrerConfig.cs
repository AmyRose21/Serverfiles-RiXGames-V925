using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record ReferrerConfig(EventSwitch Switch, int MaxLevel, IReadOnlyList<int> NewcomerGifts, IReadOnlyList<int> ReferrerGifts)
{
	public static readonly ReferrerConfig Off = new ReferrerConfig(EventSwitch.Off, 0, Array.Empty<int>(), Array.Empty<int>());

	[CompilerGenerated]
	private ReferrerConfig(ReferrerConfig original)
	{
		Switch = original.Switch;
		MaxLevel = original.MaxLevel;
		NewcomerGifts = original.NewcomerGifts;
		ReferrerGifts = original.ReferrerGifts;
	}
}
