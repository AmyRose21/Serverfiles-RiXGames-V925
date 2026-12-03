using System;
using System.Globalization;
using System.Text;

namespace RakionServer.World.Domain;

public static class ScheduleNotices
{
	public const string Sender = "RiXGames";

	public static string Plain(string text, int max = 80)
	{
		StringBuilder stringBuilder = new StringBuilder();
		string text2 = text.Normalize(NormalizationForm.FormD);
		foreach (char c in text2)
		{
			if (CharUnicodeInfo.GetUnicodeCategory(c) != UnicodeCategory.NonSpacingMark)
			{
				stringBuilder.Append((c >= ' ' && c <= '~') ? c : '?');
			}
		}
		string text3 = stringBuilder.ToString();
		if (text3.Length > max)
		{
			return text3.Substring(0, max);
		}
		return text3;
	}

	public static string ChatLine(string sender, string text, int max = 120)
	{
		string text2 = Plain(WithoutGmTag(sender)).Trim();
		string text3 = ((text2.Length > 0 && !text2.Equals("RiXGames", StringComparison.OrdinalIgnoreCase)) ? (text2 + " - " + Plain(text, 240)) : Plain(text, 240));
		if (text3.Length > max)
		{
			return text3.Substring(0, max);
		}
		return text3;
	}

	public static string WithoutGmTag(string name)
	{
		string text = name.Trim();
		if (!text.StartsWith("[GM]", StringComparison.OrdinalIgnoreCase))
		{
			return name;
		}
		string text2 = text;
		string text3 = text2.Substring(4, text2.Length - 4).Trim();
		if (text3.Length != 0)
		{
			return text3;
		}
		return name;
	}
}
