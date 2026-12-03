using System;
using RakionServer.Common;
using RakionServer.World.BotEngine;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

internal static class RoomCreationCompatibility
{
	private const byte DefaultBattleMapId = 200;

	private const byte FirstBattleMapId = 200;

	internal const int RecordNameOffset = 0;

	internal const int RecordNameSize = 41;

	internal const int RecordPasswordOffset = 41;

	internal const int RecordPasswordSize = 9;

	internal const int RecordDescriptionOffset = 50;

	internal const int RecordDescriptionSize = 201;

	internal const int RecordOptionsOffset = 251;

	internal const int RecordTypeOffset = 252;

	internal const int RecordModeOffset = 253;

	internal const int RecordRoundsOffset = 254;

	internal const int RecordDurationOffset = 255;

	internal const int RecordFragLimitOffset = 257;

	internal const int RecordMinLevelOffset = 258;

	internal const int RecordMaxLevelOffset = 259;

	internal const int RecordLevelRangeOffset = 260;

	internal const byte BattleRoomType = 2;

	internal const byte ClanWarRoomType = 3;

	internal const byte PkGameType = 8;

	internal static bool FillClanWarName925(byte[] record, string clanName)
	{
		if (record.Length <= 252 || record[252] != 3 || record[0] != 0)
		{
			return false;
		}
		WriteFixedCString(record, 0, 41, string.IsNullOrWhiteSpace(clanName) ? "Clan War" : clanName);
		return true;
	}

	internal static byte LadderRecordMode(byte mapId, byte configuredMode)
	{
		if (mapId >= 200)
		{
			return configuredMode;
		}
		return 8;
	}

	internal static byte[] BuildRecordV925(RoomCreationOptions options, byte roomType)
	{
		byte[] array = new byte[266];
		WriteFixedCString(array, 0, 41, options.Name);
		WriteFixedCString(array, 41, 9, options.Password);
		WriteFixedCString(array, 50, 201, options.Description);
		array[251] = options.MapId;
		array[252] = roomType;
		array[253] = options.Mode;
		array[254] = options.Rounds;
		array[255] = (byte)options.DurationSeconds;
		array[256] = (byte)(options.DurationSeconds >> 8);
		array[257] = options.FragLimit;
		array[258] = options.MinLevel;
		array[259] = options.MaxLevel;
		array[260] = options.LevelRangeCode;
		return array;
	}

	private static void WriteFixedCString(byte[] data, int offset, int size, string value)
	{
		GameText.Write(value, data.AsSpan(offset, size - 1));
	}

	internal static bool TryParseV925(byte[] data, out RoomCreationOptions options)
	{
		options = null;
		if (data.Length < 261)
		{
			return false;
		}
		if (!TryReadFixedCString(data, 0, 41, out string value) || !TryReadFixedCString(data, 41, 9, out string value2) || !TryReadFixedCString(data, 50, 201, out string value3))
		{
			return false;
		}
		options = new RoomCreationOptions
		{
			Name = value,
			Password = value2,
			Description = value3,
			MapId = data[251],
			Mode = data[253],
			Rounds = data[254],
			DurationSeconds = (ushort)(data[255] | (data[256] << 8)),
			FragLimit = data[257],
			MinLevel = data[258],
			MaxLevel = data[259],
			LevelRangeCode = data[260]
		};
		return true;
	}

	internal static bool TryReadRuleV925(byte[] data, out RoomCreationOptions options)
	{
		options = null;
		if (data.Length <= 251)
		{
			return false;
		}
		if (!TryReadFixedCString(data, 0, 41, out string value) || !TryReadFixedCString(data, 41, 9, out string value2) || !TryReadFixedCString(data, 50, 201, out string value3))
		{
			return false;
		}
		options = new RoomCreationOptions
		{
			Name = value,
			Password = value2,
			Description = value3,
			MapId = data[251]
		};
		return true;
	}

	internal static byte[]? MergeRuleRecordV925(byte[]? current, byte[] rule)
	{
		if (current == null || current.Length <= 251 || rule.Length <= 251)
		{
			return current;
		}
		byte[] array = (byte[])current.Clone();
		Array.Copy(rule, array, 252);
		return array;
	}

	internal static byte[] RuleEchoV925(byte[] rule)
	{
		int num = Math.Min(rule.Length, 266);
		byte[] array = new byte[num];
		Array.Copy(rule, array, num);
		return array;
	}

	private static bool TryReadFixedCString(byte[] data, int offset, int size, out string value)
	{
		value = string.Empty;
		if (offset < 0 || size <= 0 || offset > data.Length - size)
		{
			return false;
		}
		int num = Array.IndexOf(data, (byte)0, offset, size);
		int count = ((num < 0) ? size : (num - offset));
		value = GameText.GetString(data, offset, count);
		return true;
	}

	internal static RoomCreationOptions NormalizeV925(RoomCreationOptions options)
	{
		byte b = (byte)((options.MinLevel == 0) ? 1 : options.MinLevel);
		byte maxLevel = (byte)((options.MaxLevel < b) ? 99 : options.MaxLevel);
		byte b2 = options.MapId;
		byte b3 = options.Mode;
		if (b2 > 0 && b2 < 200)
		{
			b3 = 0;
		}
		else if (!BattleWorldCatalog.Supports(b2) && b3 >= 1 && b3 <= 4)
		{
			b2 = 200;
		}
		RoomCreationOptions obj = options with
		{
			MapId = b2,
			Mode = b3
		};
		byte rounds = options.Rounds;
		obj.Rounds = (byte)((rounds < 1 || rounds >= 22) ? 1 : options.Rounds);
		ushort durationSeconds = options.DurationSeconds;
		obj.DurationSeconds = (ushort)((durationSeconds >= 30 && durationSeconds <= 3600) ? options.DurationSeconds : 432);
		obj.MinLevel = b;
		obj.MaxLevel = maxLevel;
		return obj;
	}
}
