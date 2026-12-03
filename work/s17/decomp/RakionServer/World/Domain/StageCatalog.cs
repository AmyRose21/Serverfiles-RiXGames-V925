using System;
using System.Collections.Generic;
using System.Diagnostics.CodeAnalysis;

namespace RakionServer.World.Domain;

public sealed class StageCatalog
{
	private readonly IReadOnlyDictionary<byte, StageDefinition> _stages;

	private readonly IReadOnlyDictionary<byte, StageContentDefinition> _content;

	public int Count => _stages.Count;

	public StageCatalog(IEnumerable<StageDefinition> stages, IEnumerable<StageContentDefinition>? content = null)
	{
		Dictionary<byte, StageDefinition> dictionary = new Dictionary<byte, StageDefinition>();
		foreach (StageDefinition stage in stages)
		{
			bool flag = stage.Id == 0;
			if (!flag)
			{
				byte maxCharacters = stage.MaxCharacters;
				bool flag2 = ((maxCharacters < 1 || maxCharacters > 4) ? true : false);
				flag = flag2;
			}
			if (flag || stage.MinLevel == 0 || stage.MaxLevel < stage.MinLevel)
			{
				throw new ArgumentException($"Stage {stage.Id} tiene limites no válidos.");
			}
			if (!dictionary.TryAdd(stage.Id, stage))
			{
				throw new ArgumentException($"Stage {stage.Id} está duplicado.");
			}
		}
		_stages = dictionary;
		_content = BuildContent(dictionary, content ?? Array.Empty<StageContentDefinition>());
	}

	public bool TryGet(byte stageId, out StageDefinition stage)
	{
		return _stages.TryGetValue(stageId, out stage);
	}

	public bool TryGetContent(byte stageId, [NotNullWhen(true)] out StageContentDefinition? content)
	{
		return _content.TryGetValue(stageId, out content);
	}

	public bool CanEnter(byte stageId, byte level, int players, bool levelFree)
	{
		if (!TryGet(stageId, out var stage) || players < 1 || players > stage.MaxCharacters)
		{
			return false;
		}
		if (!levelFree)
		{
			if (level >= stage.MinLevel)
			{
				return level <= stage.MaxLevel;
			}
			return false;
		}
		return true;
	}

	public int MinPlayers(byte stageId)
	{
		if (!_content.TryGetValue(stageId, out StageContentDefinition value))
		{
			return 1;
		}
		return value.MinPlayers;
	}

	public bool UsesTicket(byte stageId)
	{
		if (_content.TryGetValue(stageId, out StageContentDefinition value))
		{
			return value.UseTicket;
		}
		return false;
	}

	private static IReadOnlyDictionary<byte, StageContentDefinition> BuildContent(IReadOnlyDictionary<byte, StageDefinition> stages, IEnumerable<StageContentDefinition> content)
	{
		Dictionary<byte, StageContentDefinition> dictionary = new Dictionary<byte, StageContentDefinition>();
		foreach (StageContentDefinition item in content)
		{
			ValidateContent(item);
			if (!dictionary.TryAdd(item.Id, item))
			{
				throw new ArgumentException($"Conteúdo del stage {item.Id} está duplicado.");
			}
			if (!stages.TryGetValue(item.Id, out var value))
			{
				throw new ArgumentException($"Conteúdo del stage {item.Id} no existe en stageinfo.");
			}
			if (value.MaxCharacters != item.MaxPlayers || value.MinLevel != item.MinLevel || value.MaxLevel != item.MaxLevel)
			{
				throw new ArgumentException($"Stage {item.Id} diverge entre stageinfo e LevelData.");
			}
		}
		return dictionary;
	}

	private static void ValidateContent(StageContentDefinition item)
	{
		bool flag = item.Id == 0 || item.MapId == 0 || item.TimeLimitSeconds == 0 || item.MinPlayers == 0;
		if (!flag)
		{
			byte maxPlayers = item.MaxPlayers;
			bool flag2 = ((maxPlayers < 1 || maxPlayers > 4) ? true : false);
			flag = flag2;
		}
		bool flag3 = flag || item.MinPlayers > item.MaxPlayers || item.MinLevel == 0 || item.MaxLevel < item.MinLevel;
		if (!flag3)
		{
			int count = item.Ranks.Count;
			bool flag2 = ((count == 0 || count == 5) ? true : false);
			flag3 = !flag2;
		}
		if (flag3 || item.SpawnDefinitionCount < 0 || item.NpcCount < 0 || item.FlowNodeCount < 0 || item.ReachableFlowNodeCount < 0 || item.ReachableFlowNodeCount > item.FlowNodeCount)
		{
			throw new ArgumentException($"Conteúdo del stage {item.Id} tiene limites no válidos.");
		}
		HashSet<byte> hashSet = new HashSet<byte>();
		foreach (StageRankDefinition rank in item.Ranks)
		{
			byte maxPlayers = rank.Rank;
			flag3 = ((maxPlayers < 1 || maxPlayers > 5) ? true : false);
			if (flag3 || rank.Multiplier <= 0m || !hashSet.Add(rank.Rank))
			{
				throw new ArgumentException($"Ranks del stage {item.Id} son no válidos.");
			}
		}
	}
}
