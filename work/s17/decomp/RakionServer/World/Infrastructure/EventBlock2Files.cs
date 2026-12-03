using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public static class EventBlock2Files
{
	public const string PlayRewardFile = "evento-play-reward.json";

	public const string AttendanceFile = "evento-asistencia.json";

	public const string SpecialDiscountFile = "evento-descuento-especial.json";

	public const string SaleEventFile = "evento-descuento-horario.json";

	public const string GoldLotteryFile = "evento-sorteo-oro.json";

	private static int Int(JsonElement root, string property, int fallback)
	{
		if (!root.TryGetProperty(property, out var value))
		{
			return fallback;
		}
		return value.GetInt32();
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

	public static PlayRewardConfig ParsePlayReward(JsonElement root)
	{
		return new PlayRewardConfig(EventSwitchFiles.ParseSwitch(root), Int(root, "partidasNecesarias", 5), Int(root, "maximoDiario", 1), Ids(root, "regalos"));
	}

	public static AttendanceConfig ParseAttendance(JsonElement root)
	{
		JsonElement value;
		return new AttendanceConfig(EventSwitchFiles.ParseSwitch(root), root.TryGetProperty("ciclo", out value) ? (value.GetString() ?? "") : "", Ids(root, "regalos"));
	}

	public static SpecialDiscountConfig ParseSpecialDiscount(JsonElement root)
	{
		return new SpecialDiscountConfig(EventSwitchFiles.ParseSwitch(root), Int(root, "limiteDiario", 1));
	}

	public static SaleEventConfig ParseSaleEvent(JsonElement root)
	{
		JsonElement value;
		string text = (root.TryGetProperty("categoria", out value) ? (value.GetString() ?? "") : "cash");
		byte b;
		switch (text.Trim().ToLowerInvariant())
		{
		case "cash":
			b = 0;
			break;
		case "oro":
		case "gold":
			b = 1;
			break;
		case "ambos":
		case "todo":
			b = 2;
			break;
		default:
			throw new FormatException("descuento por horario: categoría '" + text + "' desconocida (cash, oro o ambos)");
		}
		byte category = b;
		List<int> list = Ids(root, "tipos");
		if (list.Any((int t) => (t < 0 || t > 31) ? true : false))
		{
			throw new FormatException("descuento por horario: los tipos van de 0 a 31");
		}
		int num = Int(root, "porcentaje", 10);
		if ((num < 0 || num > 255) ? true : false)
		{
			throw new FormatException("descuento por horario: 'porcentaje' debe estar entre 1 y 99");
		}
		return new SaleEventConfig(EventSwitchFiles.ParseSwitch(root), (byte)num, EventBlock2Rules.TypeMask(list), category);
	}

	public static GoldLotteryConfig ParseGoldLottery(JsonElement root)
	{
		return new GoldLotteryConfig(EventSwitchFiles.ParseSwitch(root), Int(root, "probabilidad", 0), Int(root, "oro", 0));
	}

	public static EventSwitchFile<PlayRewardConfig> PlayReward(string directory)
	{
		return new EventSwitchFile<PlayRewardConfig>(Path.Combine(directory, "evento-play-reward.json"), ParsePlayReward, EventBlock2Rules.Validate, PlayRewardConfig.Off, "Play reward");
	}

	public static EventSwitchFile<AttendanceConfig> Attendance(string directory)
	{
		return new EventSwitchFile<AttendanceConfig>(Path.Combine(directory, "evento-asistencia.json"), ParseAttendance, EventBlock2Rules.Validate, AttendanceConfig.Off, "Asistencia");
	}

	public static EventSwitchFile<SpecialDiscountConfig> SpecialDiscount(string directory)
	{
		return new EventSwitchFile<SpecialDiscountConfig>(Path.Combine(directory, "evento-descuento-especial.json"), ParseSpecialDiscount, EventBlock2Rules.Validate, SpecialDiscountConfig.Off, "Descuento especial");
	}

	public static EventSwitchFile<SaleEventConfig> SaleEvent(string directory)
	{
		return new EventSwitchFile<SaleEventConfig>(Path.Combine(directory, "evento-descuento-horario.json"), ParseSaleEvent, EventBlock2Rules.Validate, SaleEventConfig.Off, "Descuento por horario");
	}

	public static EventSwitchFile<GoldLotteryConfig> GoldLottery(string directory)
	{
		return new EventSwitchFile<GoldLotteryConfig>(Path.Combine(directory, "evento-sorteo-oro.json"), ParseGoldLottery, EventBlock2Rules.Validate, GoldLotteryConfig.Off, "Sorteo de oro");
	}
}
