using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record NthPurchaseConfig(EventSwitch Switch, string Cycle, int Every, IReadOnlyList<int> Purchases, int Gift, bool CashOnly) : IEventSwitchConfig
{
	public static readonly NthPurchaseConfig Off = new NthPurchaseConfig(EventSwitch.Off, "", 0, Array.Empty<int>(), 0, CashOnly: true);

	[CompilerGenerated]
	private NthPurchaseConfig(NthPurchaseConfig original)
	{
		Switch = original.Switch;
		Cycle = original.Cycle;
		Every = original.Every;
		Purchases = original.Purchases;
		Gift = original.Gift;
		CashOnly = original.CashOnly;
	}
}
