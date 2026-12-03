using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public static class GachaCatalog925Loader
{
	private static readonly Regex ItemPattern = new Regex("<GachaItem\\s+GroupNum=\"(\\d+)\"\\s+ItemID=\"(\\d+)\"[^>]*?LimitTime=\"(\\d+)\"[^>]*?Class\\s*=\"(\\d+)\"", RegexOptions.CultureInvariant);

	public static IReadOnlyList<GachaItem> TryLoad()
	{
		string text = Environment.GetEnvironmentVariable("RAKION_GACHA925") ?? "";
		if (text.Length == 0)
		{
			string text2 = Environment.GetEnvironmentVariable("RAKION_ITEMS925") ?? "";
			if (text2.Length > 0)
			{
				text = Path.Combine(Path.GetDirectoryName(text2) ?? "", "xml", "gachapon", "gachaponitemlist.xml");
			}
		}
		if (text.Length == 0 || !File.Exists(text))
		{
			return Array.Empty<GachaItem>();
		}
		try
		{
			return Parse(Encoding.Latin1.GetString(File.ReadAllBytes(text)));
		}
		catch (Exception ex) when (((ex is IOException || ex is FormatException || ex is OverflowException) ? 1 : 0) != 0)
		{
			Log.Warn("gacha", "gachaponitemlist.xml no usable ({0}): {1}", text, ex.Message);
			return Array.Empty<GachaItem>();
		}
	}

	public static IReadOnlyList<GachaItem> Parse(string text)
	{
		List<GachaItem> list = new List<GachaItem>();
		foreach (Match item in ItemPattern.Matches(text))
		{
			list.Add(new GachaItem(int.Parse(item.Groups[2].Value, CultureInfo.InvariantCulture), byte.Parse(item.Groups[1].Value, CultureInfo.InvariantCulture), byte.Parse(item.Groups[4].Value, CultureInfo.InvariantCulture), int.Parse(item.Groups[3].Value, CultureInfo.InvariantCulture)));
		}
		return list;
	}
}
