using System;
using System.Text.RegularExpressions;
using RakionServer.World.Database;

namespace RakionServer.World.Domain;

public static class InventoryStackPotionRules
{
	public static byte Validate(byte source, byte destination, int sourceItem, int destinationItem, ItemDef? sourceDef = null, ItemDef? destinationDef = null)
	{
		if (source == destination || sourceItem == 0 || destinationItem == 0)
		{
			return 3;
		}
		if (!StorageEconomyRules.IsPotion(sourceItem) || !StorageEconomyRules.IsPotion(destinationItem))
		{
			return 4;
		}
		if (!SameKind(sourceItem, destinationItem, sourceDef, destinationDef))
		{
			return 3;
		}
		return 0;
	}

	public static bool SameKind(int sourceItem, int destinationItem, ItemDef? sourceDef, ItemDef? destinationDef)
	{
		if (sourceItem == destinationItem)
		{
			return true;
		}
		if (sourceDef == null || destinationDef == null)
		{
			return false;
		}
		if ((sourceItem - 12000) / 200 != (destinationItem - 12000) / 200)
		{
			return false;
		}
		string text = BaseName(sourceDef.Name);
		string b = BaseName(destinationDef.Name);
		if (text.Length > 0)
		{
			return string.Equals(text, b, StringComparison.OrdinalIgnoreCase);
		}
		return false;
	}

	private static string BaseName(string? name)
	{
		return Regex.Replace(name ?? "", "\\s*\\(\\s*[0-9]+\\s*EA\\s*\\)\\s*$", "", RegexOptions.IgnoreCase).Trim();
	}
}
