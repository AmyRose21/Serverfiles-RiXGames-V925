using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class GachaRules
{
	public const int DrawCash = 1500;

	public const int RedrawCash = 2000;

	public const int PreviewGold = 3000;

	public const int Fillers = 3;

	public const double ChosenChanceMin = 0.15;

	public const double ChosenChanceMax = 0.35;

	public const byte AllClasses = 63;

	public static (bool Second, int Amount)? Ticket(int itemId)
	{
		return itemId switch
		{
			10183 => (false, 1), 
			10184 => (false, 5), 
			10185 => (false, 10), 
			10186 => (false, 20), 
			10187 => (false, 50), 
			10188 => (true, 1), 
			10189 => (true, 5), 
			10190 => (true, 10), 
			10191 => (true, 20), 
			10192 => (true, 50), 
			_ => null, 
		};
	}

	public static bool IsOffered(GachaItem item, byte characterClass)
	{
		if (item.Group == 0 && item.ClassMask != 0)
		{
			if (item.ClassMask != 63)
			{
				if (characterClass < 6)
				{
					return (item.ClassMask & (1 << (int)characterClass)) != 0;
				}
				return false;
			}
			return true;
		}
		return false;
	}

	public static int[] PickFillers(IReadOnlyList<int> offered, int chosen, Func<double> unit)
	{
		List<int> list = new List<int>();
		foreach (int item in offered)
		{
			if (item != chosen && !list.Contains(item))
			{
				list.Add(item);
			}
		}
		if (list.Count < 3)
		{
			throw new InvalidOperationException("Catálogo del gacha insuficiente.");
		}
		int[] array = new int[3];
		for (int i = 0; i < 3; i++)
		{
			int index = Math.Min(list.Count - 1, (int)(unit() * (double)list.Count));
			array[i] = list[index];
			list.RemoveAt(index);
		}
		return array;
	}

	public static int RollPrize(int chosen, IReadOnlyList<int> candidates, Func<double> unit)
	{
		List<int> list = new List<int>();
		foreach (int candidate in candidates)
		{
			if (candidate != chosen)
			{
				list.Add(candidate);
			}
		}
		bool num = list.Count < candidates.Count;
		double num2 = 0.15 + unit() * 0.19999999999999998;
		if (num && (list.Count == 0 || unit() < num2))
		{
			return chosen;
		}
		if (list.Count == 0)
		{
			throw new ArgumentException("Sin candidatos.", "candidates");
		}
		return list[Math.Min(list.Count - 1, (int)(unit() * (double)list.Count))];
	}
}
