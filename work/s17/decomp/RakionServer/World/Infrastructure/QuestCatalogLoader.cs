using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public static class QuestCatalogLoader
{
	private sealed record QuestCatalogDocument(string QuestSourceSha256, string TutorialSourceSha256, List<TutorialQuestDefinition> TutorialQuests, List<QuestReward> TutorialRewards);

	private const string ResourceName = "RakionServer.World.Data.quest-definitions-v925.json";

	private const string QuestXmlResourceName = "RakionServer.World.Data.quest-v925.xml";

	public static QuestCatalog LoadEmbedded()
	{
		Assembly assembly = typeof(QuestCatalogLoader).Assembly;
		using Stream utf8Json = assembly.GetManifestResourceStream("RakionServer.World.Data.quest-definitions-v925.json") ?? throw new InvalidOperationException("Recurso RakionServer.World.Data.quest-definitions-v925.json ausente.");
		QuestCatalogDocument questCatalogDocument = JsonSerializer.Deserialize<QuestCatalogDocument>(utf8Json, new JsonSerializerOptions
		{
			PropertyNameCaseInsensitive = true
		}) ?? throw new InvalidDataException("Catálogo de misiones v925 vacío.");
		if (string.IsNullOrWhiteSpace(questCatalogDocument.QuestSourceSha256) || string.IsNullOrWhiteSpace(questCatalogDocument.TutorialSourceSha256))
		{
			throw new InvalidDataException("El catálogo de misiones v925 no declara sus fuentes.");
		}
		return new QuestCatalog(QuestXmlParser.Parse(ReadQuestXml(assembly, questCatalogDocument.QuestSourceSha256)), questCatalogDocument.TutorialQuests, questCatalogDocument.TutorialRewards);
	}

	private static string ReadQuestXml(Assembly assembly, string expectedSha256)
	{
		using Stream stream = assembly.GetManifestResourceStream("RakionServer.World.Data.quest-v925.xml") ?? throw new InvalidOperationException("Recurso RakionServer.World.Data.quest-v925.xml ausente.");
		using MemoryStream memoryStream = new MemoryStream();
		stream.CopyTo(memoryStream);
		byte[] array = memoryStream.ToArray();
		string text = Convert.ToHexString(SHA256.HashData(array));
		if (!text.Equals(expectedSha256, StringComparison.OrdinalIgnoreCase))
		{
			throw new InvalidDataException("quest.xml embebido (" + text + ") no es la fuente v925 declarada.");
		}
		return Encoding.UTF8.GetString(array);
	}
}
