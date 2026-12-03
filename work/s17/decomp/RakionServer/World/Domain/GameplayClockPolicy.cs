using System;

namespace RakionServer.World.Domain;

public static class GameplayClockPolicy
{
	public const int DefaultTickIntervalMs = 150;

	public const int DefaultStatusBeatMs = 1000;

	public static GameplayTickMode ParseMode(string? raw, GameplayTickMode fallback = GameplayTickMode.Auto)
	{
		if (string.IsNullOrWhiteSpace(raw))
		{
			return fallback;
		}
		switch (raw.Trim().ToLowerInvariant())
		{
		case "0":
		case "auto":
		case "echo":
			return GameplayTickMode.Auto;
		case "1":
		case "always":
		case "on":
			return GameplayTickMode.Always;
		case "2":
		case "none":
		case "off":
			return GameplayTickMode.Off;
		default:
			return fallback;
		}
	}

	public static string FormatMode(GameplayTickMode mode)
	{
		return mode switch
		{
			GameplayTickMode.Always => "always", 
			GameplayTickMode.Off => "off", 
			_ => "auto", 
		};
	}

	public static bool SendsPeriodicTick(GameplayTickMode mode, bool clientEchoedTick)
	{
		return mode switch
		{
			GameplayTickMode.Always => true, 
			GameplayTickMode.Off => false, 
			_ => clientEchoedTick, 
		};
	}

	public static bool NeedsStatusBeat(int statusBeatMs, Guid sessionSpawnMatchId, Guid statusBeatMatchId, Guid matchId)
	{
		if (statusBeatMs > 0)
		{
			if (!(matchId == Guid.Empty) && !(sessionSpawnMatchId != matchId))
			{
				return statusBeatMatchId != matchId;
			}
			return true;
		}
		return false;
	}
}
