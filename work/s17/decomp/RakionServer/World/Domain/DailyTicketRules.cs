using System;

namespace RakionServer.World.Domain;

public static class DailyTicketRules
{
	public const int FreePerDay = 3;

	public static int Today()
	{
		return DateOnly.FromDateTime(DateTime.Now).DayNumber;
	}
}
