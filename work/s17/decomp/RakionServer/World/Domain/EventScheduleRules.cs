using System;
using System.IO;
using System.Linq;

namespace RakionServer.World.Domain;

public static class EventScheduleRules
{
	public static string? Validate(EventScheduleConfig config)
	{
		foreach (ScheduleWindow window in config.Windows)
		{
			string text = (string.IsNullOrWhiteSpace(window.Name) ? window.Target : window.Name);
			if (!ScheduleTargets.All.Contains(window.Target))
			{
				return text + ": evento '" + window.Target + "' desconocido (letras o criatura; EXP/oro van en evento-hot-time.json)";
			}
			string text2 = ValidateWindow(window, text);
			if (text2 != null)
			{
				return text2;
			}
			if (window.File != null && !IsRelativeInside(window.File))
			{
				return text + ": 'archivo' debe ser una ruta relativa dentro de la carpeta de config";
			}
		}
		return null;
	}

	public static string? ValidateWindow(ScheduleWindow window, string name)
	{
		DateTime? from = window.From;
		if (from.HasValue)
		{
			DateTime valueOrDefault = from.GetValueOrDefault();
			from = window.To;
			if (from.HasValue)
			{
				DateTime valueOrDefault2 = from.GetValueOrDefault();
				if (valueOrDefault2 <= valueOrDefault)
				{
					return name + ": 'hasta' debe ser posterior a 'desde'";
				}
			}
		}
		if (!window.DayStart.HasValue != !window.DayEnd.HasValue)
		{
			return name + ": 'horas' necesita inicio y fin";
		}
		TimeSpan? dayStart = window.DayStart;
		if (dayStart.HasValue)
		{
			TimeSpan valueOrDefault3 = dayStart.GetValueOrDefault();
			dayStart = window.DayEnd;
			if (dayStart.HasValue)
			{
				TimeSpan valueOrDefault4 = dayStart.GetValueOrDefault();
				if (valueOrDefault3 == valueOrDefault4)
				{
					return name + ": 'horas' con inicio y fin iguales";
				}
			}
		}
		return null;
	}

	private static bool IsRelativeInside(string file)
	{
		if (!string.IsNullOrWhiteSpace(file) && !Path.IsPathRooted(file))
		{
			return !file.Replace('\\', '/').Split('/').Any((string part) => part == "..");
		}
		return false;
	}

	public static bool Matches(ScheduleWindow window, DateTime now)
	{
		DateTime? from = window.From;
		if (from.HasValue)
		{
			DateTime valueOrDefault = from.GetValueOrDefault();
			if (now < valueOrDefault)
			{
				return false;
			}
		}
		from = window.To;
		if (from.HasValue)
		{
			DateTime valueOrDefault2 = from.GetValueOrDefault();
			if (now >= valueOrDefault2)
			{
				return false;
			}
		}
		DayOfWeek dayOfWeek = now.DayOfWeek;
		TimeSpan? dayStart = window.DayStart;
		if (dayStart.HasValue)
		{
			TimeSpan valueOrDefault3 = dayStart.GetValueOrDefault();
			dayStart = window.DayEnd;
			if (dayStart.HasValue)
			{
				TimeSpan valueOrDefault4 = dayStart.GetValueOrDefault();
				TimeSpan timeOfDay = now.TimeOfDay;
				if (valueOrDefault3 < valueOrDefault4)
				{
					if (timeOfDay < valueOrDefault3 || timeOfDay >= valueOrDefault4)
					{
						return false;
					}
				}
				else if (!(timeOfDay >= valueOrDefault3))
				{
					if (!(timeOfDay < valueOrDefault4))
					{
						return false;
					}
					dayOfWeek = now.AddDays(-1.0).DayOfWeek;
				}
			}
		}
		if (window.Days.Count != 0)
		{
			return window.Days.Contains(dayOfWeek);
		}
		return true;
	}

	public static bool IsScheduled(EventScheduleConfig? config, string target)
	{
		string target2 = target;
		if ((object)config != null && config.Enabled)
		{
			return config.Windows.Any((ScheduleWindow window) => window.Target == target2);
		}
		return false;
	}

	public static ScheduleWindow? Open(EventScheduleConfig? config, string target, DateTime now)
	{
		string target2 = target;
		if ((object)config != null && config.Enabled)
		{
			return config.Windows.FirstOrDefault((ScheduleWindow window) => window.Target == target2 && Matches(window, now));
		}
		return null;
	}
}
