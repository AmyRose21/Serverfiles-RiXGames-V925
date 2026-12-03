using System;
using System.Collections.Generic;
using System.IO;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public static class PlayerCurve925Loader
{
	public static Dictionary<(byte Cls, byte Level), int>? TryLoad()
	{
		string text = Environment.GetEnvironmentVariable("RAKION_PLAYERS925") ?? "";
		if (text.Length == 0)
		{
			string text2 = Environment.GetEnvironmentVariable("RAKION_CREATURES925") ?? "";
			if (text2.Length > 0)
			{
				text = Path.Combine(Path.GetDirectoryName(text2) ?? "", "players.dat");
			}
		}
		if (text.Length == 0 || !File.Exists(text))
		{
			return null;
		}
		try
		{
			return PlayerCurve925.Parse(File.ReadAllBytes(text));
		}
		catch (Exception ex) when (((ex is IOException || ex is FormatException) ? 1 : 0) != 0)
		{
			Log.Warn("level", "players.dat v925 no usable ({0}): {1}", text, ex.Message);
			return null;
		}
	}
}
