using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text.Json;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public sealed class LimitedSaleScheduleFile
{
	public const string FileName = "venta-limitada.json";

	private const string DateFormat = "yyyy-MM-dd HH:mm";

	private DateTime? _lastWrite;

	public string Path { get; }

	public LimitedSaleSchedule? Current { get; private set; }

	public LimitedSaleScheduleFile(string path)
	{
		Path = path;
		base._002Ector();
	}

	public bool Reload()
	{
		DateTime? dateTime = (File.Exists(Path) ? new DateTime?(File.GetLastWriteTimeUtc(Path)) : null);
		if (dateTime == _lastWrite)
		{
			return false;
		}
		_lastWrite = dateTime;
		if (!dateTime.HasValue)
		{
			Log.Warn("shop", "venta limitada cerrada: no existe {0}", Path);
			return Replace(null);
		}
		try
		{
			LimitedSaleSchedule limitedSaleSchedule = Parse(File.ReadAllText(Path));
			string text = LimitedSaleRules.Validate(limitedSaleSchedule);
			if (text != null)
			{
				throw new FormatException(text);
			}
			Log.Ok("shop", "venta limitada cargada: {0:yyyy-MM-dd HH:mm} → {1:yyyy-MM-dd HH:mm}, {2} objeto(s)", limitedSaleSchedule.Start, limitedSaleSchedule.End, limitedSaleSchedule.Offers.Count);
			return Replace(limitedSaleSchedule);
		}
		catch (Exception ex) when (((ex is JsonException || ex is FormatException || ex is KeyNotFoundException || ex is InvalidOperationException || ex is IOException) ? 1 : 0) != 0)
		{
			Log.Error("shop", "{0} inválido, se mantiene la venta anterior: {1}", Path, ex.Message);
			return false;
		}
	}

	private bool Replace(LimitedSaleSchedule? schedule)
	{
		Current = schedule;
		return true;
	}

	public static LimitedSaleSchedule Parse(string json)
	{
		using JsonDocument jsonDocument = JsonDocument.Parse(json);
		JsonElement rootElement = jsonDocument.RootElement;
		List<LimitedSaleOffer> list = new List<LimitedSaleOffer>();
		foreach (JsonElement item in rootElement.GetProperty("objetos").EnumerateArray())
		{
			list.Add(new LimitedSaleOffer(item.GetProperty("item").GetUInt16(), item.GetProperty("precio").GetInt32(), item.GetProperty("cantidad").GetInt32()));
		}
		return new LimitedSaleSchedule(Date(rootElement, "inicio"), Date(rootElement, "cierre"), list);
	}

	private static DateTime Date(JsonElement root, string name)
	{
		return DateTime.ParseExact(root.GetProperty(name).GetString() ?? "", "yyyy-MM-dd HH:mm", CultureInfo.InvariantCulture, DateTimeStyles.AssumeLocal);
	}
}
