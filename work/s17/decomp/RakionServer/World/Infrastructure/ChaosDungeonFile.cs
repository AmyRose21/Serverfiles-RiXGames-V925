using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Text.Json;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public sealed class ChaosDungeonFile
{
	[CompilerGenerated]
	private string _003Cpath_003EP;

	public const string FileName = "chaos-dungeon.json";

	private DateTime? _lastWrite;

	public ChaosDungeonConfig? Current { get; private set; }

	public ChaosDungeonFile(string path)
	{
		_003Cpath_003EP = path;
		base._002Ector();
	}

	public void Reload()
	{
		DateTime? dateTime = (File.Exists(_003Cpath_003EP) ? new DateTime?(File.GetLastWriteTimeUtc(_003Cpath_003EP)) : null);
		if (dateTime == _lastWrite)
		{
			return;
		}
		_lastWrite = dateTime;
		if (!dateTime.HasValue)
		{
			Current = null;
			return;
		}
		try
		{
			ChaosDungeonConfig chaosDungeonConfig = Parse(File.ReadAllText(_003Cpath_003EP));
			string text = ChaosDungeonRules.Validate(chaosDungeonConfig);
			if (text != null)
			{
				throw new FormatException(text);
			}
			Current = chaosDungeonConfig;
			Log.Ok("stage", "recompensa del Chaos Dungeon {0}: stages {1}", chaosDungeonConfig.Active ? "ACTIVA" : "apagada", string.Join(", ", chaosDungeonConfig.Stages.Select((ChaosDungeonStage stage) => stage.StageId)));
		}
		catch (Exception ex) when (((ex is JsonException || ex is FormatException || ex is KeyNotFoundException || ex is InvalidOperationException || ex is IOException || ex is OverflowException) ? 1 : 0) != 0)
		{
			Log.Error("stage", "{0} inválido, se mantiene la configuración anterior: {1}", _003Cpath_003EP, ex.Message);
		}
	}

	public static ChaosDungeonConfig Parse(string json)
	{
		using JsonDocument jsonDocument = JsonDocument.Parse(json);
		JsonElement rootElement = jsonDocument.RootElement;
		JsonElement value;
		return new ChaosDungeonConfig(rootElement.GetProperty("activo").GetBoolean(), !rootElement.TryGetProperty("avisar", out value) || value.GetBoolean(), rootElement.GetProperty("stages").EnumerateArray().Select(ParseStage)
			.ToList());
	}

	private static ChaosDungeonStage ParseStage(JsonElement stage)
	{
		JsonElement value;
		JsonElement value2;
		JsonElement value4;
		JsonElement value3;
		return new ChaosDungeonStage(stage.GetProperty("stage").GetByte(), stage.TryGetProperty("nombre", out value) ? (value.GetString() ?? string.Empty) : string.Empty, (from rank in stage.GetProperty("rangos").EnumerateArray()
			select new ChaosDungeonRank(rank.GetProperty("rango").GetByte(), rank.GetProperty("exp").GetUInt32(), rank.GetProperty("oro").GetUInt32())).ToList(), stage.TryGetProperty("objetos", out value2) ? (from item in value2.EnumerateArray()
			select new ChristmasGift(item.GetProperty("item").GetInt32(), (!item.TryGetProperty("peso", out value4)) ? 1 : value4.GetInt32())).ToList() : new List<ChristmasGift>(), stage.TryGetProperty("objetosPorPartida", out value3) ? value3.GetInt32() : 0);
	}
}
