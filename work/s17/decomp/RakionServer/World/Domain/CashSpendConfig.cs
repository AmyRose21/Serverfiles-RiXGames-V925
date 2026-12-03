using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record CashSpendConfig(EventSwitch Switch, string Cycle, IReadOnlyList<CashGoal> Goals) : IEventSwitchConfig
{
	public static readonly CashSpendConfig Off = new CashSpendConfig(EventSwitch.Off, "", Array.Empty<CashGoal>());

	[CompilerGenerated]
	private CashSpendConfig(CashSpendConfig original)
	{
		Switch = original.Switch;
		Cycle = original.Cycle;
		Goals = original.Goals;
	}
}
