using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Runtime.CompilerServices;
using System.Text;
using System.Text.Json;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public sealed class EventScheduleFile
{
	[CompilerGenerated]
	private string _003Cpath_003EP;

	public const string FileName = "eventos-horario.json";

	private DateTime? _lastWrite;

	public EventScheduleConfig? Current { get; private set; }

	public EventScheduleFile(string path)
	{
		_003Cpath_003EP = path;
		base._002Ector();
	}

	public bool Reload()
	{
		DateTime? dateTime = (File.Exists(_003Cpath_003EP) ? new DateTime?(File.GetLastWriteTimeUtc(_003Cpath_003EP)) : null);
		if (dateTime == _lastWrite)
		{
			return false;
		}
		_lastWrite = dateTime;
		if (!dateTime.HasValue)
		{
			Current = null;
			return true;
		}
		try
		{
			EventScheduleConfig eventScheduleConfig = Parse(File.ReadAllText(_003Cpath_003EP));
			string text = EventScheduleRules.Validate(eventScheduleConfig);
			if (text != null)
			{
				throw new FormatException(text);
			}
			Current = eventScheduleConfig;
			Log.Ok("event", "horario de eventos {0}: {1} ventana(s)", eventScheduleConfig.Enabled ? "HABILITADO" : "apagado", eventScheduleConfig.Windows.Count);
			return true;
		}
		catch (Exception ex) when (((ex is JsonException || ex is FormatException || ex is KeyNotFoundException || ex is InvalidOperationException || ex is IOException || ex is ArgumentException) ? 1 : 0) != 0)
		{
			Log.Error("event", "{0} inválido, se mantiene el horario anterior: {1}", _003Cpath_003EP, ex.Message);
			return false;
		}
	}

	public static EventScheduleConfig Parse(string json)
	{
		using JsonDocument jsonDocument = JsonDocument.Parse(json, new JsonDocumentOptions
		{
			CommentHandling = JsonCommentHandling.Skip,
			AllowTrailingCommas = true
		});
		JsonElement rootElement = jsonDocument.RootElement;
		JsonElement value;
		bool enabled = rootElement.TryGetProperty("habilitado", out value) && value.GetBoolean();
		List<ScheduleWindow> list = new List<ScheduleWindow>();
		if (rootElement.TryGetProperty("ventanas", out var value2))
		{
			foreach (JsonElement item in value2.EnumerateArray())
			{
				list.Add(ParseWindow(item));
			}
		}
		return new EventScheduleConfig(enabled, list);
	}

	internal static ScheduleWindow ParseWindow(JsonElement item, string? defaultTarget = null)
	{
		string text = Text(item, "evento") ?? defaultTarget ?? throw new FormatException("ventana sin 'evento'");
		string text2 = Text(item, "nombre") ?? text;
		string text3 = Text(item, "desde");
		DateTime? from = ((text3 != null) ? new DateTime?(ParseDate(text3, text2, inclusiveDay: false)) : null);
		string text4 = Text(item, "hasta");
		DateTime? to = ((text4 != null) ? new DateTime?(ParseDate(text4, text2, inclusiveDay: true)) : null);
		HashSet<DayOfWeek> hashSet = new HashSet<DayOfWeek>();
		if (item.TryGetProperty("dias", out var value))
		{
			foreach (JsonElement item2 in value.EnumerateArray())
			{
				hashSet.Add(ParseDay(item2.GetString() ?? "", text2));
			}
		}
		TimeSpan? dayStart = null;
		TimeSpan? dayEnd = null;
		string text5 = Text(item, "horas");
		if (text5 != null)
		{
			string[] array = text5.Split('-', StringSplitOptions.TrimEntries);
			if (array.Length != 2 || !TimeSpan.TryParseExact(array[0], "h\\:mm", CultureInfo.InvariantCulture, out var result) || !TimeSpan.TryParseExact(array[1], "h\\:mm", CultureInfo.InvariantCulture, out var result2))
			{
				throw new FormatException(text2 + ": 'horas' debe ser \"HH:mm-HH:mm\"");
			}
			dayStart = result;
			dayEnd = result2;
		}
		return new ScheduleWindow(text2, text, from, to, hashSet, dayStart, dayEnd, Text(item, "archivo"));
	}

	private static string? Text(JsonElement item, string property)
	{
		if (!item.TryGetProperty(property, out var value) || value.ValueKind != JsonValueKind.String)
		{
			return null;
		}
		return value.GetString();
	}

	private static DateTime ParseDate(string text, string name, bool inclusiveDay)
	{
		if (DateTime.TryParseExact(text, "yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture, DateTimeStyles.None, out var result))
		{
			return result;
		}
		if (DateTime.TryParseExact(text, "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out var result2))
		{
			if (!inclusiveDay)
			{
				return result2;
			}
			return result2.AddDays(1.0);
		}
		throw new FormatException(name + ": fecha '" + text + "' (use \"yyyy-MM-dd HH:mm\" o \"yyyy-MM-dd\")");
	}

	private static DayOfWeek ParseDay(string text, string name)
	{
		switch (RemoveAccents(text.Trim().ToLowerInvariant()))
		{
		case "lun":
		case "mon":
		case "monday":
		case "lunes":
			return DayOfWeek.Monday;
		case "mar":
		case "tue":
		case "martes":
		case "tuesday":
			return DayOfWeek.Tuesday;
		case "mie":
		case "wed":
		case "miercoles":
		case "wednesday":
			return DayOfWeek.Wednesday;
		case "jue":
		case "thu":
		case "jueves":
		case "thursday":
			return DayOfWeek.Thursday;
		case "vie":
		case "fri":
		case "friday":
		case "viernes":
			return DayOfWeek.Friday;
		case "sab":
		case "sat":
		case "sabado":
		case "saturday":
			return DayOfWeek.Saturday;
		case "sun":
		case "dom":
		case "sunday":
		case "domingo":
			return DayOfWeek.Sunday;
		default:
			throw new FormatException(name + ": día '" + text + "' desconocido");
		}
	}

	private static string RemoveAccents(string text)
	{
		StringBuilder stringBuilder = new StringBuilder();
		string text2 = text.Normalize(NormalizationForm.FormD);
		foreach (char c in text2)
		{
			if (CharUnicodeInfo.GetUnicodeCategory(c) != UnicodeCategory.NonSpacingMark)
			{
				stringBuilder.Append(c);
			}
		}
		return stringBuilder.ToString();
	}
}
