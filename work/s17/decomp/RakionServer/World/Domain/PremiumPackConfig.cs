using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record PremiumPackConfig(EventSwitch Switch, IReadOnlyList<PremiumPackDefinition> Packs) : IEventSwitchConfig
{
	public const int MaxId = 4;

	public static readonly PremiumPackConfig Off = new PremiumPackConfig(EventSwitch.Off, Array.Empty<PremiumPackDefinition>());

	public static readonly IReadOnlyList<PremiumPackDefinition> ClientPacks = new global::_003C_003Ez__ReadOnlyArray<PremiumPackDefinition>(new PremiumPackDefinition[2]
	{
		new PremiumPackDefinition(0, 10225, 30, Daily: true, new global::_003C_003Ez__ReadOnlyArray<PremiumGift>(new PremiumGift[2]
		{
			new PremiumGift(10183, 24),
			new PremiumGift(10084, 24)
		})),
		new PremiumPackDefinition(1, 10255, 30, Daily: false, new global::_003C_003Ez__ReadOnlyArray<PremiumGift>(new PremiumGift[2]
		{
			new PremiumGift(10256, 720),
			new PremiumGift(10159, 720)
		}))
	});

	[CompilerGenerated]
	private PremiumPackConfig(PremiumPackConfig original)
	{
		Switch = original.Switch;
		Packs = original.Packs;
	}
}
