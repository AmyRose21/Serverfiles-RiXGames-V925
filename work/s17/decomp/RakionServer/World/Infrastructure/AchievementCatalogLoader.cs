using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public static class AchievementCatalogLoader
{
	private sealed record Document(string SourceSha256, List<AchievementDefinition> MainAchievements, List<SubAchievementDefinition> SubAchievements, List<AchievementEffectDefinition> Effects);

	private const string ResourceName = "RakionServer.World.Data.achievement-definitions-v925.json";

	public static AchievementCatalog LoadEmbedded()
	{
		using Stream utf8Json = typeof(AchievementCatalogLoader).Assembly.GetManifestResourceStream("RakionServer.World.Data.achievement-definitions-v925.json") ?? throw new InvalidOperationException("Recurso de logros v925 ausente.");
		Document document = JsonSerializer.Deserialize<Document>(utf8Json, new JsonSerializerOptions
		{
			PropertyNameCaseInsensitive = true
		}) ?? throw new InvalidDataException("Catálogo de logros v925 vacío.");
		if (string.IsNullOrWhiteSpace(document.SourceSha256))
		{
			throw new InvalidDataException("El catálogo de logros no declara su fuente.");
		}
		return new AchievementCatalog(document.MainAchievements, document.SubAchievements, document.Effects);
	}
}
