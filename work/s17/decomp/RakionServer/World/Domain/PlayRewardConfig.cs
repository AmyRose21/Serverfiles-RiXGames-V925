using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record PlayRewardConfig(EventSwitch Switch, int RoundsNeeded, int DailyMax, IReadOnlyList<int> Gifts) : IEventSwitchConfig
{
	public static readonly PlayRewardConfig Off = new PlayRewardConfig(EventSwitch.Off, 5, 1, Array.Empty<int>());

	[CompilerGenerated]
	private PlayRewardConfig(PlayRewardConfig original)
	{
		Switch = original.Switch;
		RoundsNeeded = original.RoundsNeeded;
		DailyMax = original.DailyMax;
		Gifts = original.Gifts;
	}
}
