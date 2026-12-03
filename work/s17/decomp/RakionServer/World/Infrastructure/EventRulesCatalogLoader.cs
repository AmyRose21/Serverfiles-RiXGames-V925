using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public static class EventRulesCatalogLoader
{
	private sealed record Document(Dictionary<string, string> Sources, List<StageRewardDefinition> StageRewards, List<EquipmentEffectsDefinition> EquipmentEffects, int PopupPercentage, List<SpecialDiscountDefinition> SpecialDiscounts, List<KillCountDefinition> KillCount, int NoticeImageCount);

	private const string ResourceName = "RakionServer.World.Data.event-rules-v925.json";

	public static EventRulesCatalog LoadEmbedded()
	{
		using Stream utf8Json = typeof(EventRulesCatalogLoader).Assembly.GetManifestResourceStream("RakionServer.World.Data.event-rules-v925.json") ?? throw new InvalidOperationException("Recurso RakionServer.World.Data.event-rules-v925.json ausente.");
		Document document = JsonSerializer.Deserialize<Document>(utf8Json, new JsonSerializerOptions
		{
			PropertyNameCaseInsensitive = true
		}) ?? throw new InvalidDataException("Catálogo Stage/Event v925 vacío.");
		if (document.Sources == null || document.Sources.Count != 5 || document.Sources.Values.Any(string.IsNullOrWhiteSpace))
		{
			throw new InvalidDataException("El catálogo Stage/Event v925 no declara sus fuentes.");
		}
		return new EventRulesCatalog(document.StageRewards, document.EquipmentEffects, document.SpecialDiscounts, document.KillCount, document.PopupPercentage, document.NoticeImageCount);
	}
}
