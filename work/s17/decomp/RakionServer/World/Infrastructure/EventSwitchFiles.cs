using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public static class EventSwitchFiles
{
	public const string SuperModeFile = "evento-super-mode.json";

	public const string HotTimeFile = "evento-hot-time.json";

	public const string OnePlusOneFile = "evento-uno-mas-uno.json";

	public const string KillCountFile = "evento-kill-count.json";

	public const string EventTicketFile = "evento-ticket.json";

	public const string ReferrerFile = "evento-recomendador.json";

	public static T Parse<T>(string json, Func<JsonElement, T> parse)
	{
		using JsonDocument jsonDocument = JsonDocument.Parse(json, new JsonDocumentOptions
		{
			CommentHandling = JsonCommentHandling.Skip,
			AllowTrailingCommas = true
		});
		return parse(jsonDocument.RootElement);
	}

	public static EventSwitch ParseSwitch(JsonElement root)
	{
		JsonElement value;
		bool active = root.TryGetProperty("activo", out value) && value.GetBoolean();
		List<ScheduleWindow> list = new List<ScheduleWindow>();
		if (root.TryGetProperty("ventanas", out var value2))
		{
			foreach (JsonElement item in value2.EnumerateArray())
			{
				list.Add(EventScheduleFile.ParseWindow(item, "evento"));
			}
		}
		return new EventSwitch(active, list);
	}

	public static HotTimeConfig ParseHotTime(JsonElement root)
	{
		JsonElement value;
		JsonElement value2;
		return new HotTimeConfig(ParseSwitch(root), root.TryGetProperty("exp", out value) ? value.GetDouble() : 1.0, root.TryGetProperty("oro", out value2) ? value2.GetDouble() : 1.0);
	}

	public static OnePlusOneConfig ParseOnePlusOne(JsonElement root)
	{
		return new OnePlusOneConfig(ParseSwitch(root), Ids(root, "objetos").ToHashSet());
	}

	public static ReferrerConfig ParseReferrer(JsonElement root)
	{
		JsonElement value;
		return new ReferrerConfig(ParseSwitch(root), root.TryGetProperty("nivelMaximo", out value) ? value.GetInt32() : 0, Ids(root, "regaloNuevo"), Ids(root, "regaloRecomendador"));
	}

	private static List<int> Ids(JsonElement root, string property)
	{
		if (!root.TryGetProperty(property, out var value) || value.ValueKind != JsonValueKind.Array)
		{
			return new List<int>();
		}
		return (from id in value.EnumerateArray()
			select id.GetInt32()).ToList();
	}

	public static EventSwitchFile<EventSwitch> Switch(string directory, string file, string label)
	{
		string label2 = label;
		return new EventSwitchFile<EventSwitch>(Path.Combine(directory, file), ParseSwitch, (EventSwitch config) => EventSwitchRules.Validate(config, label2), EventSwitch.Off, label2);
	}

	public static EventSwitchFile<HotTimeConfig> HotTime(string directory)
	{
		return new EventSwitchFile<HotTimeConfig>(Path.Combine(directory, "evento-hot-time.json"), ParseHotTime, EventSwitchRules.Validate, HotTimeConfig.Off, "Hot Time");
	}

	public static EventSwitchFile<OnePlusOneConfig> OnePlusOne(string directory)
	{
		return new EventSwitchFile<OnePlusOneConfig>(Path.Combine(directory, "evento-uno-mas-uno.json"), ParseOnePlusOne, EventSwitchRules.Validate, OnePlusOneConfig.Off, "1+1");
	}

	public static EventSwitchFile<ReferrerConfig> Referrer(string directory)
	{
		return new EventSwitchFile<ReferrerConfig>(Path.Combine(directory, "evento-recomendador.json"), ParseReferrer, EventSwitchRules.Validate, ReferrerConfig.Off, "bono por recomendador");
	}
}
