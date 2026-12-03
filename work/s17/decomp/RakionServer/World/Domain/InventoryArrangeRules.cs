using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class InventoryArrangeRules
{
	public const int CellsPerBag = 30;

	public static bool IsBagUsable(int bag, int bagCount, int boxCells)
	{
		if (bag >= 0 && bag < bagCount)
		{
			return (bag + 1) * 30 <= boxCells;
		}
		return false;
	}

	public static int[] Order(IReadOnlyList<int> items, IReadOnlyList<int> levels, int bag)
	{
		IReadOnlyList<int> levels2 = levels;
		IReadOnlyList<int> items2 = items;
		int num = bag * 30;
		List<int> list = new List<int>(30);
		for (int i = num; i < num + 30 && i < items2.Count; i++)
		{
			if (items2[i] != 0)
			{
				list.Add(i);
			}
		}
		list.Sort(delegate(int a, int b)
		{
			int num2 = items2[a].CompareTo(items2[b]);
			if (num2 != 0)
			{
				return num2;
			}
			int num3 = Level(b).CompareTo(Level(a));
			return (num3 == 0) ? a.CompareTo(b) : num3;
		});
		int[] array = new int[30];
		for (int j = 0; j < 30; j++)
		{
			array[j] = ((j < list.Count) ? list[j] : (-1));
		}
		return array;
		int Level(int cell)
		{
			if (cell >= levels2.Count)
			{
				return 0;
			}
			return levels2[cell];
		}
	}

	public static bool IsIdentity(int[] order, int bag)
	{
		for (int i = 0; i < order.Length; i++)
		{
			if (order[i] >= 0 && order[i] != bag * 30 + i)
			{
				return false;
			}
		}
		return true;
	}
}
