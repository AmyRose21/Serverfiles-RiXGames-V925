using System;

namespace RakionServer.World.Domain;

public static class StageLevelFreePolicy
{
	public const long DurationMinutes = 1440L;

	public static long CurrentMinuteMarker(DateTime value)
	{
		DateTime dateTime = ((value.Kind == DateTimeKind.Utc) ? value.ToLocalTime() : value);
		checked
		{
			return unchecked((long)DateOnly.FromDateTime(dateTime).DayNumber + 366L) * 1440 + unchecked((long)dateTime.Hour) * 60L + dateTime.Minute;
		}
	}

	public static bool IsActive(long marker, DateTime now)
	{
		if (marker > 0)
		{
			return marker + 1440 >= CurrentMinuteMarker(now);
		}
		return false;
	}
}
