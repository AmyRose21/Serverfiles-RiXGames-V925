using System;

namespace RakionServer.World.BotEngine;

internal static class BattleWorldCatalog
{
	private static readonly string[] Worlds = new string[14]
	{
		"LevelsSV\\Icefield\\Icefield.wld", "LevelsSV\\Tomb\\Tomb.wld", "LevelsSV\\Draco\\Draco.wld", "LevelsSV\\Snake\\Snake.wld", "LevelsSV\\Altar\\Altar.wld", "LevelsSV\\Covolt\\Covolt.wld", "LevelsSV\\Castle\\Castle.wld", "LevelsSV\\Lava\\Lava.wld", "LevelsSV\\Lava2\\Lava2.wld", "LevelsSV\\Cage\\Cage.wld",
		"LevelsSV\\Gravity\\Gravity.wld", "LevelsSV\\Mammoth\\Mammoth.wld", "LevelsSV\\Underground\\Underground.wld", "LevelsSV\\EightArenas\\EightArenas.wld"
	};

	private const byte FirstBattleMapId = 200;

	public static bool Supports(byte mapId)
	{
		if (mapId >= 200)
		{
			return mapId - 200 < Worlds.Length;
		}
		return false;
	}

	public static string Resolve(byte mapId)
	{
		int num = mapId - 200;
		if (num < 0 || num >= Worlds.Length)
		{
			throw new ArgumentOutOfRangeException("mapId", mapId, "Mapa battle no suportado pelo Bot Engine Host.");
		}
		return Worlds[num];
	}
}
