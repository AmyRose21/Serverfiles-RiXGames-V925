using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Text.Json;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public sealed class LetterEventFile
{
	[CompilerGenerated]
	private string _003Cpath_003EP;

	public const string FileName = "evento-letras.json";

	private DateTime? _lastWrite;

	public LetterEventConfig? Current { get; private set; }

	public LetterEventFile(string path)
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
			LetterEventConfig letterEventConfig = Parse(File.ReadAllText(_003Cpath_003EP));
			string text = LetterEventRules.Validate(letterEventConfig);
			if (text != null)
			{
				throw new FormatException(text);
			}
			Current = letterEventConfig;
			Log.Ok("event", "evento de letras {0}: {1} letra(s), {2} palabra(s), {3} punto(s) por caja ({4} con Power User)", letterEventConfig.Active ? "ACTIVO" : "apagado", letterEventConfig.Letters.Count, letterEventConfig.Words.Count, letterEventConfig.PointsPerBox, letterEventConfig.BoxPointsFor(powerUser: true));
		}
		catch (Exception ex) when (((ex is JsonException || ex is FormatException || ex is KeyNotFoundException || ex is InvalidOperationException || ex is IOException) ? 1 : 0) != 0)
		{
			Log.Error("event", "{0} inválido, se mantiene la configuración anterior: {1}", _003Cpath_003EP, ex.Message);
		}
	}

	public static LetterEventConfig Parse(string json)
	{
		using JsonDocument jsonDocument = JsonDocument.Parse(json);
		JsonElement rootElement = jsonDocument.RootElement;
		List<LetterDef> letters = (from letter in rootElement.GetProperty("letras").EnumerateArray()
			select new LetterDef(letter.GetProperty("id").GetByte(), Weight(letter, "deathmatch"), Weight(letter, "teamDeath"), Weight(letter, "golem"), Weight(letter, "boss"))).ToList();
		List<WordDef> words = (from word in rootElement.GetProperty("palabras").EnumerateArray()
			select new WordDef((from id in word.GetProperty("letras").EnumerateArray()
				select id.GetByte()).ToList(), word.GetProperty("puntos").GetInt32(), Optional(word, "puntosPower"))).ToList();
		return new LetterEventConfig(rootElement.GetProperty("activo").GetBoolean(), rootElement.GetProperty("puntosPorCaja").GetInt32(), rootElement.GetProperty("probabilidadCaja").GetInt32(), letters, words, Optional(rootElement, "puntosPorCajaPower"));
	}

	private static int? Optional(JsonElement element, string name)
	{
		if (!element.TryGetProperty(name, out var value))
		{
			return null;
		}
		return value.GetInt32();
	}

	private static int Weight(JsonElement letter, string mode)
	{
		if (!letter.TryGetProperty(mode, out var value))
		{
			return 0;
		}
		return value.GetInt32();
	}
}
