using System.Collections.Generic;
using RakionServer.World.Database;

namespace RakionServer.World.Domain;

public static class ComposeRules
{
	public const int ComposeItem = 10136;

	public const int RemoverItem = 10163;

	public const int ExtractItem = 10164;

	public const byte DualistClass = 32;

	private static readonly HashSet<int> NotComposable = new HashSet<int> { 1096, 2296, 3096, 4096, 5096 };

	public static bool CanCompose(ItemDef baseItem, ItemDef form)
	{
		if (IsGear(baseItem) && IsGear(form) && !NotComposable.Contains(baseItem.Id) && !NotComposable.Contains(form.Id) && baseItem.Type == form.Type && baseItem.Class == form.Class)
		{
			return baseItem.ComposeGroup == form.ComposeGroup;
		}
		return false;
	}

	public static int AppearanceOf(int formItemId, int formAppearance)
	{
		if (formAppearance == 0)
		{
			return formItemId;
		}
		return formAppearance;
	}

	public static bool CanExtract(ItemDef item)
	{
		if (IsGear(item) && item.Extractable)
		{
			return item.Class != 32;
		}
		return false;
	}

	private static bool IsGear(ItemDef item)
	{
		return item.Type <= 5;
	}
}
