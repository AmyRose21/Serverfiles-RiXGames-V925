using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record AttendanceConfig(EventSwitch Switch, string Cycle, IReadOnlyList<int> Gifts) : IEventSwitchConfig
{
	public const int Slots = 8;

	public static readonly AttendanceConfig Off = new AttendanceConfig(EventSwitch.Off, "", Array.Empty<int>());

	[CompilerGenerated]
	private AttendanceConfig(AttendanceConfig original)
	{
		Switch = original.Switch;
		Cycle = original.Cycle;
		Gifts = original.Gifts;
	}
}
