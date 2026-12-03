using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Text.Json;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public sealed class RoundCreatureEventFile
{
	[CompilerGenerated]
	private string _003Cpath_003EP;

	public const string FileName = "evento-criatura-ronda.json";

	private DateTime? _lastWrite;

	public RoundCreatureEventConfig? Current { get; private set; }

	public RoundCreatureEventFile(string path)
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
			RoundCreatureEventConfig roundCreatureEventConfig = Parse(File.ReadAllText(_003Cpath_003EP));
			string text = RoundCreatureRules.Validate(roundCreatureEventConfig);
			if (text != null)
			{
				throw new FormatException(text);
			}
			Current = roundCreatureEventConfig;
			Log.Ok("event", "evento de criatura en ronda '{0}' {1}: {2} criatura(s), {3} marcador(es), {4} regalo(s)", roundCreatureEventConfig.Name, roundCreatureEventConfig.Active ? "ACTIVO" : "apagado", roundCreatureEventConfig.Creatures.Count, roundCreatureEventConfig.Markers.Count, roundCreatureEventConfig.Gifts.Count);
		}
		catch (Exception ex) when (((ex is JsonException || ex is FormatException || ex is KeyNotFoundException || ex is InvalidOperationException || ex is IOException || ex is OverflowException) ? 1 : 0) != 0)
		{
			Log.Error("event", "{0} inválido, se mantiene la configuración anterior: {1}", _003Cpath_003EP, ex.Message);
		}
	}

	public static RoundCreatureEventConfig Parse(string json)
	{
		using JsonDocument jsonDocument = JsonDocument.Parse(json);
		JsonElement rootElement = jsonDocument.RootElement;
		JsonElement value;
		JsonElement value4;
		JsonElement value2;
		JsonElement value3;
		return new RoundCreatureEventConfig(rootElement.GetProperty("activo").GetBoolean(), rootElement.TryGetProperty("nombre", out value) ? (value.GetString() ?? string.Empty) : string.Empty, (from creature in rootElement.GetProperty("criaturas").EnumerateArray()
			select new RoundCreatureOption(creature.GetProperty("id").GetInt32(), (!creature.TryGetProperty("peso", out value4)) ? 1 : value4.GetInt32())).ToList(), (from marker in rootElement.GetProperty("marcadores").EnumerateArray()
			select marker.GetByte()).ToList(), rootElement.TryGetProperty("probabilidadRonda", out value2) ? value2.GetInt32() : 100, (from mode in rootElement.GetProperty("modos").EnumerateArray()
			select mode.GetByte()).ToHashSet(), (from gift in rootElement.GetProperty("regalos").EnumerateArray()
			select new ChristmasGift(gift.GetProperty("item").GetInt32(), (!gift.TryGetProperty("peso", out value3)) ? 1 : value3.GetInt32())).ToList());
	}
}
