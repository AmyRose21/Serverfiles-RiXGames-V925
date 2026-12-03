using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record EventSwitch(bool Active, IReadOnlyList<ScheduleWindow> Windows)
{
	public static readonly EventSwitch Off = new EventSwitch(Active: false, Array.Empty<ScheduleWindow>());

	public bool IsOn(DateTime now)
	{
		if (Active)
		{
			if (Windows.Count != 0)
			{
				return Windows.Any((ScheduleWindow window) => EventScheduleRules.Matches(window, now));
			}
			return true;
		}
		return false;
	}

	[CompilerGenerated]
	private EventSwitch(EventSwitch original)
	{
		Active = original.Active;
		Windows = original.Windows;
	}
}
