using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public static class LobbyAnnouncementRules
{
	public const int MaxMessages = 3;

	public const int DefaultMinutes = 0;

	public const int DefaultRepeatSeconds = 0;

	public static IReadOnlyList<string> Lines(LobbyAnnouncementsConfig? config)
	{
		LobbyAnnouncementsConfig config2 = config;
		if ((object)config2 != null && config2.Enabled)
		{
			return config2.Messages.Select((string message) => ScheduleNotices.ChatLine(config2.Sender, message)).ToList();
		}
		return new List<string>();
	}

	public static bool InWindow(LobbyAnnouncementsConfig? config, DateTime loginUtc, DateTime nowUtc)
	{
		if ((object)config != null && config.Enabled)
		{
			if (config.Minutes != 0)
			{
				return nowUtc - loginUtc < TimeSpan.FromMinutes(config.Minutes);
			}
			return true;
		}
		return false;
	}

	public static bool Due(LobbyAnnouncementsConfig config, DateTime? lastSentUtc, DateTime nowUtc)
	{
		if (lastSentUtc.HasValue)
		{
			if (config.RepeatSeconds > 0)
			{
				return nowUtc - lastSentUtc.Value >= TimeSpan.FromSeconds(config.RepeatSeconds);
			}
			return false;
		}
		return true;
	}

	public static string? Validate(LobbyAnnouncementsConfig config)
	{
		int minutes = config.Minutes;
		if ((minutes < 0 || minutes > 1440) ? true : false)
		{
			return "'minutos' debe ser 0 (sin límite) o estar entre 1 y 1440";
		}
		if (config.RepeatSeconds != 0 && (config.RepeatSeconds < 15 || config.RepeatSeconds > 3600))
		{
			return "'repetirCadaSegundos' debe ser 0 o estar entre 15 y 3600";
		}
		if (config.Messages.Count > 3)
		{
			return $"máximo {3} anuncios activos";
		}
		return null;
	}
}
