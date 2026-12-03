using System;

namespace RakionServer.World.Domain;

public readonly record struct KillTally(uint TotalKills, DateOnly? KillDay, uint DayKills, uint DailyMax)
{
	public uint TodayKills(DateOnly today)
	{
		if (!(KillDay == today))
		{
			return 0u;
		}
		return DayKills;
	}

	public KillTally Credit(DateOnly today)
	{
		checked
		{
			uint num = TodayKills(today) + 1;
			return new KillTally(TotalKills + 1, today, num, Math.Max(DailyMax, num));
		}
	}
}
