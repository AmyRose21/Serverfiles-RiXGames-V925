using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Text.Json;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public sealed class ChristmasEventFile
{
	[CompilerGenerated]
	private string _003Cpath_003EP;

	public const string FileName = "evento-navidad.json";

	private DateTime? _lastWrite;

	public ChristmasEventConfig? Current { get; private set; }

	public ChristmasEventFile(string path)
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
			ChristmasEventConfig christmasEventConfig = Parse(File.ReadAllText(_003Cpath_003EP));
			string text = ChristmasEventRules.Validate(christmasEventConfig);
			if (text != null)
			{
				throw new FormatException(text);
			}
			Current = christmasEventConfig;
			Log.Ok("event", "evento de criatura de temporada {0}: criatura {1}, {2} marcador(es), {3} regalo(s)", christmasEventConfig.Active ? "ACTIVO" : "apagado", christmasEventConfig.CreatureId, christmasEventConfig.Markers.Count, christmasEventConfig.Gifts.Count);
		}
		catch (Exception ex) when (((ex is JsonException || ex is FormatException || ex is KeyNotFoundException || ex is InvalidOperationException || ex is IOException || ex is OverflowException) ? 1 : 0) != 0)
		{
			Log.Error("event", "{0} inválido, se mantiene la configuración anterior: {1}", _003Cpath_003EP, ex.Message);
		}
	}

	public static ChristmasEventConfig Parse(string json)
	{
		using JsonDocument jsonDocument = JsonDocument.Parse(json);
		JsonElement rootElement = jsonDocument.RootElement;
		JsonElement value;
		JsonElement value2;
		return new ChristmasEventConfig(rootElement.GetProperty("activo").GetBoolean(), rootElement.GetProperty("criatura").GetInt32(), (from marker in rootElement.GetProperty("marcadores").EnumerateArray()
			select marker.GetByte()).ToList(), rootElement.TryGetProperty("probabilidadRonda", out value) ? value.GetInt32() : 100, (from mode in rootElement.GetProperty("modos").EnumerateArray()
			select mode.GetByte()).ToHashSet(), (from gift in rootElement.GetProperty("regalos").EnumerateArray()
			select new ChristmasGift(gift.GetProperty("item").GetInt32(), (!gift.TryGetProperty("peso", out value2)) ? 1 : value2.GetInt32())).ToList());
	}
}
