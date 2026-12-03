using System;
using System.Collections.Generic;
using System.IO;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public static class CreatureCurve925Loader
{
	public static Dictionary<(int Npc, byte Level), long>? TryLoad()
	{
		string text = Environment.GetEnvironmentVariable("RAKION_CREATURES925") ?? "";
		if (text.Length == 0 || !File.Exists(text))
		{
			return null;
		}
		try
		{
			return CreatureCurve925.Parse(File.ReadAllBytes(text));
		}
		catch (Exception ex) when (((ex is IOException || ex is FormatException) ? 1 : 0) != 0)
		{
			Log.Warn("level", "creatures.dat v925 no usable ({0}): {1}", text, ex.Message);
			return null;
		}
	}
}
