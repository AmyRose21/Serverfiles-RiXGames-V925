using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.Json;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public static class EventBlock3Files
{
	public const string CashReturnFile = "evento-devolucion-cash.json";

	public const string CashSpendFile = "evento-consumo-cash.json";

	public const string NthPurchaseFile = "evento-compra-n.json";

	public const string Enchant20File = "evento-encantar-20.json";

	public const string PremiumPackFile = "evento-premium-pack.json";

	private static readonly string[] DateFormats = new string[2] { "yyyy-MM-dd HH:mm", "yyyy-MM-dd" };

	private static int Int(JsonElement root, string property, int fallback)
	{
		if (!root.TryGetProperty(property, out var value))
		{
			return fallback;
		}
		return value.GetInt32();
	}

	private static bool Bool(JsonElement root, string property, bool fallback)
	{
		if (!root.TryGetProperty(property, out var value))
		{
			return fallback;
		}
		return value.GetBoolean();
	}

	private static string Text(JsonElement root, string property)
	{
		if (!root.TryGetProperty(property, out var value))
		{
			return "";
		}
		return (value.GetString() ?? "").Trim();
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

	private static IEnumerable<JsonElement> Objects(JsonElement root, string property)
	{
		JsonElement value;
		return (root.TryGetProperty(property, out value) && value.ValueKind == JsonValueKind.Array) ? value.EnumerateArray() : default(JsonElement.ArrayEnumerator);
	}

	private static DateTime? Date(JsonElement root, string property, string name)
	{
		string text = Text(root, property);
		if (text.Length == 0)
		{
			return null;
		}
		if (!DateTime.TryParseExact(text, DateFormats, CultureInfo.InvariantCulture, DateTimeStyles.None, out var result))
		{
			throw new FormatException(name + ": '" + property + "' debe ser \"aaaa-mm-dd\" o \"aaaa-mm-dd hh:mm\"");
		}
		return result;
	}

	public static CashReturnConfig ParseCashReturn(JsonElement root)
	{
		return new CashReturnConfig(EventSwitchFiles.ParseSwitch(root), Text(root, "ciclo"), Date(root, "inicio", "devolución de cash"), Date(root, "fin", "devolución de cash"), Ids(root, "devolucion"), Int(root, "clasificacion", 10), Int(root, "avisoGanadoresDias", 7));
	}

	public static CashSpendConfig ParseCashSpend(JsonElement root)
	{
		return new CashSpendConfig(EventSwitchFiles.ParseSwitch(root), Text(root, "ciclo"), (from goal in Objects(root, "metas")
			select new CashGoal(Int(goal, "cash", 0), Int(goal, "regalo", 0)) into goal
			orderby goal.Cash
			select goal).ToList());
	}

	public static NthPurchaseConfig ParseNthPurchase(JsonElement root)
	{
		return new NthPurchaseConfig(EventSwitchFiles.ParseSwitch(root), Text(root, "ciclo"), Int(root, "cada", 0), Ids(root, "compras"), Int(root, "regalo", 0), Bool(root, "soloCash", fallback: true));
	}

	public static Enchant20Config ParseEnchant20(JsonElement root)
	{
		return new Enchant20Config(EventSwitchFiles.ParseSwitch(root));
	}

	public static PremiumPackConfig ParsePremiumPack(JsonElement root)
	{
		JsonElement value;
		List<PremiumPackDefinition> packs = (root.TryGetProperty("paquetes", out value) ? (from pack in Objects(root, "paquetes")
			select new PremiumPackDefinition(Int(pack, "id", -1), Int(pack, "objeto", 0), Int(pack, "dias", 30), Bool(pack, "diario", fallback: false), (from gift in Objects(pack, "regalos")
				select new PremiumGift(Int(gift, "objeto", 0), Int(gift, "horas", 0))).ToList())).ToList() : PremiumPackConfig.ClientPacks.ToList());
		return new PremiumPackConfig(EventSwitchFiles.ParseSwitch(root), packs);
	}

	public static EventSwitchFile<CashReturnConfig> CashReturn(string directory)
	{
		return new EventSwitchFile<CashReturnConfig>(Path.Combine(directory, "evento-devolucion-cash.json"), ParseCashReturn, EventBlock3Rules.Validate, CashReturnConfig.Off, "Devolución de cash");
	}

	public static EventSwitchFile<CashSpendConfig> CashSpend(string directory)
	{
		return new EventSwitchFile<CashSpendConfig>(Path.Combine(directory, "evento-consumo-cash.json"), ParseCashSpend, EventBlock3Rules.Validate, CashSpendConfig.Off, "Consumo de cash");
	}

	public static EventSwitchFile<NthPurchaseConfig> NthPurchase(string directory)
	{
		return new EventSwitchFile<NthPurchaseConfig>(Path.Combine(directory, "evento-compra-n.json"), ParseNthPurchase, EventBlock3Rules.Validate, NthPurchaseConfig.Off, "Compra N-ésima");
	}

	public static EventSwitchFile<Enchant20Config> Enchant20(string directory)
	{
		return new EventSwitchFile<Enchant20Config>(Path.Combine(directory, "evento-encantar-20.json"), ParseEnchant20, EventBlock3Rules.Validate, Enchant20Config.Off, "Encantar +20");
	}

	public static EventSwitchFile<PremiumPackConfig> PremiumPack(string directory)
	{
		return new EventSwitchFile<PremiumPackConfig>(Path.Combine(directory, "evento-premium-pack.json"), ParsePremiumPack, EventBlock3Rules.Validate, PremiumPackConfig.Off, "Premium Pack");
	}
}
