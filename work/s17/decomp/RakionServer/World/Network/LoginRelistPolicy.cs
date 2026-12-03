using System;
using System.Collections.Generic;

namespace RakionServer.World.Network;

public static class LoginRelistPolicy
{
	public static readonly int[] DefaultDelaysMs = Array.Empty<int>();

	public static int[] ParseDelays(string? raw)
	{
		if (raw == null)
		{
			return (int[])DefaultDelaysMs.Clone();
		}
		List<int> list = new List<int>();
		string[] array = raw.Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
		for (int i = 0; i < array.Length; i++)
		{
			if (int.TryParse(array[i], out var result) && result > 0)
			{
				list.Add(result);
			}
		}
		return list.ToArray();
	}
}
