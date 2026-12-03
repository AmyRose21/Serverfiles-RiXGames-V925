using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record CashReturnConfig(EventSwitch Switch, string Cycle, DateTime? Start, DateTime? End, IReadOnlyList<int> RefundPercents, int RankingSize, int WinnersNoticeDays) : IEventSwitchConfig
{
	public const int MaxPlaces = 10;

	public static readonly CashReturnConfig Off = new CashReturnConfig(EventSwitch.Off, "", null, null, Array.Empty<int>(), 10, 7);

	[CompilerGenerated]
	private CashReturnConfig(CashReturnConfig original)
	{
		Switch = original.Switch;
		Cycle = original.Cycle;
		Start = original.Start;
		End = original.End;
		RefundPercents = original.RefundPercents;
		RankingSize = original.RankingSize;
		WinnersNoticeDays = original.WinnersNoticeDays;
	}
}
