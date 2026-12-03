using System;

namespace RakionServer.World.Domain;

public static class CellProgression
{
	public const int MaxClientLevel = 99;

	public static CellProgressionChange Project(EquippedCellState current, uint reportedExp, Func<int, byte, long?> threshold, long level99Cap, uint maxAppliedExp = 100u)
	{
		if (current.RowId <= 0 || current.ItemId < 8000 || current.ItemId >= 9000 || current.Exp < 0 || reportedExp == 0 || level99Cap <= 0)
		{
			return new CellProgressionChange(current, current, reportedExp, 0u);
		}
		uint num = Math.Min(reportedExp, maxAppliedExp);
		long num2 = checked(current.Exp + num);
		int arg = current.ItemId - 8000;
		int i;
		for (i = Math.Clamp((int)current.Level, 1, 99); i < 99; i++)
		{
			long? num3 = threshold(arg, (byte)(i + 1));
			if (!num3.HasValue || num2 < num3.Value)
			{
				break;
			}
		}
		if (i >= 99)
		{
			num2 = Math.Min(num2, threshold(arg, 100).GetValueOrDefault(level99Cap));
		}
		EquippedCellState after = current with
		{
			Level = (byte)i,
			Exp = num2
		};
		return new CellProgressionChange(current, after, reportedExp, num);
	}
}
