using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Text.Json;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public sealed class CreatureComboFile
{
	[CompilerGenerated]
	private string _003Cpath_003EP;

	public const string FileName = "creature-combo.json";

	private DateTime? _lastWrite;

	public CreatureComboConfig Current { get; private set; }

	public CreatureComboFile(string path)
	{
		_003Cpath_003EP = path;
		Current = CreatureComboRules.Default;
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
			Current = CreatureComboRules.Default;
			return;
		}
		try
		{
			CreatureComboConfig creatureComboConfig = Parse(File.ReadAllText(_003Cpath_003EP));
			string text = CreatureComboRules.Validate(creatureComboConfig);
			if (text != null)
			{
				throw new FormatException(text);
			}
			Current = creatureComboConfig;
			Log.Ok("event", "Creature Combo: criaturas {0}, regalo {1}", string.Join("/", creatureComboConfig.Creatures), (creatureComboConfig.Gift == null) ? "ninguno" : $"'{creatureComboConfig.Gift.Id}' ({creatureComboConfig.Gift.Items.Count} objeto(s))");
		}
		catch (Exception ex) when (((ex is JsonException || ex is FormatException || ex is KeyNotFoundException || ex is InvalidOperationException || ex is IOException || ex is OverflowException) ? 1 : 0) != 0)
		{
			Log.Error("event", "{0} inválido, se mantiene la configuración anterior: {1}", _003Cpath_003EP, ex.Message);
		}
	}

	public static CreatureComboConfig Parse(string json)
	{
		using JsonDocument jsonDocument = JsonDocument.Parse(json);
		JsonElement rootElement = jsonDocument.RootElement;
		List<int> creatures = (from id in rootElement.GetProperty("criaturas").EnumerateArray()
			select id.GetInt32()).ToList();
		List<StageJewelryBonus.Percent> tiers = (from tier in rootElement.GetProperty("bonos").EnumerateArray()
			select new StageJewelryBonus.Percent(tier.GetProperty("exp").GetInt32(), tier.GetProperty("oro").GetInt32())).ToList();
		CreatureComboGift gift = null;
		if (rootElement.TryGetProperty("regalo", out var value) && value.ValueKind == JsonValueKind.Object)
		{
			gift = new CreatureComboGift(value.GetProperty("id").GetString() ?? "", (from id in value.GetProperty("objetos").EnumerateArray()
				select id.GetInt32()).ToList(), value.TryGetProperty("aviso", out var value2) ? (value2.GetString() ?? "") : "");
		}
		JsonElement value3;
		string completeNotice = (rootElement.TryGetProperty("avisoCompleto", out value3) ? (value3.GetString() ?? "") : null);
		return new CreatureComboConfig(creatures, tiers, gift, completeNotice);
	}
}
