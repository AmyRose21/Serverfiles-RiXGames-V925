using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class DevelopRules
{
	public static DevelopRecipe? Find(IReadOnlyList<DevelopRecipe> recipes, int itemId)
	{
		foreach (DevelopRecipe recipe in recipes)
		{
			if (recipe.ItemId == itemId)
			{
				return recipe;
			}
		}
		return null;
	}

	public static int[]? Spend(IReadOnlyList<int> counters, DevelopRecipe recipe)
	{
		int[] array = new int[DecomposeRules.Materials.Length];
		for (int i = 0; i < array.Length; i++)
		{
			int num = ((i < counters.Count) ? counters[i] : 0);
			int num2 = ((i < recipe.Cost.Length) ? recipe.Cost[i] : 0);
			if (num < num2)
			{
				return null;
			}
			array[i] = num - num2;
		}
		return array;
	}
}
