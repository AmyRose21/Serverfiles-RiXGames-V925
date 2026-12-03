using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using RakionServer.World.Domain;

namespace RakionServer.World.Infrastructure;

public static class StageContentLoader
{
	private const string ResourceName = "RakionServer.World.Data.stage-content-v925.json";

	public const int ExpectedStageCount = 83;

	public static IReadOnlyList<StageContentDefinition> LoadEmbedded()
	{
		using Stream utf8Json = typeof(StageContentLoader).Assembly.GetManifestResourceStream("RakionServer.World.Data.stage-content-v925.json") ?? throw new InvalidOperationException("Recurso RakionServer.World.Data.stage-content-v925.json ausente.");
		return JsonSerializer.Deserialize<List<StageContentDefinition>>(utf8Json, new JsonSerializerOptions
		{
			PropertyNameCaseInsensitive = true
		}) ?? throw new InvalidDataException("Catálogo de conteúdo de stages está vazio.");
	}
}
