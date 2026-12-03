using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public static class QuestScrollRules
{
	public static int? Pick(IReadOnlyList<QuestScrollEntry> entries, Func<int, int> nextBelow)
	{
		int num = entries.Sum((QuestScrollEntry entry) => entry.Rate);
		if (num <= 0)
		{
			return null;
		}
		int num2 = nextBelow(num);
		foreach (QuestScrollEntry entry in entries)
		{
			if (num2 < entry.Rate)
			{
				return entry.QuestId;
			}
			num2 -= entry.Rate;
		}
		return null;
	}
}
