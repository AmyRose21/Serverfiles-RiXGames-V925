using System;

namespace RakionServer.World.Domain;

public readonly record struct AchievementCounterKey(int Type, string Terms1, string Terms2)
{
	public static AchievementCounterKey Of(int type, string? terms1 = null, string? terms2 = null)
	{
		return new AchievementCounterKey(type, Normalize(terms1), Normalize(terms2));
	}

	public static string Normalize(string? term)
	{
		if (!string.IsNullOrWhiteSpace(term) && !term.Trim().Equals("None", StringComparison.OrdinalIgnoreCase))
		{
			return term.Trim();
		}
		return "";
	}
}
