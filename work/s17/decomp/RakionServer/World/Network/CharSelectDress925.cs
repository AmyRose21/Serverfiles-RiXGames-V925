using System;
using System.Collections.Generic;

namespace RakionServer.World.Network;

public static class CharSelectDress925
{
	public const int ExperimentDelayMs = 1200;

	public const int Disabled = -1;

	public const int MaxDelayMs = 30000;

	public static bool MirrorMoveOrder => Environment.GetEnvironmentVariable("RAKION_V925_CHARSEL_MOVE_SWAP") == "1";

	public static int ParseDelay(string? raw)
	{
		return -1;
	}

	public static List<byte[]> Build(IReadOnlyList<ActiveZone925Frames.Record> activeItems)
	{
		ArgumentNullException.ThrowIfNull(activeItems, "activeItems");
		SortedSet<byte> sortedSet = new SortedSet<byte>();
		List<ActiveZone925Frames.Record> list = new List<ActiveZone925Frames.Record>(activeItems.Count);
		foreach (ActiveZone925Frames.Record activeItem in activeItems)
		{
			if (activeItem.ItemId != 0 && activeItem.Slot < 17)
			{
				sortedSet.Add(activeItem.Slot);
				list.Add(activeItem);
			}
		}
		if (sortedSet.Count == 0)
		{
			return new List<byte[]>();
		}
		return ActiveZone925Frames.Build(Array.Empty<ActiveZone925Frames.Record>(), list, new List<byte>(sortedSet), MirrorMoveOrder);
	}
}
