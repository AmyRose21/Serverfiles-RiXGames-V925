using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public static class ChaosDungeonRules
{
	public const string Goal = "chaosdungeon";

	public static bool IsChaosGoal(string goal)
	{
		return string.Equals(goal, "chaosdungeon", StringComparison.OrdinalIgnoreCase);
	}

	public static string? Validate(ChaosDungeonConfig config)
	{
		if (config.Stages.Select((ChaosDungeonStage stage) => stage.StageId).Distinct().Count() != config.Stages.Count)
		{
			return "stages: hay un stage repetido";
		}
		foreach (ChaosDungeonStage stage in config.Stages)
		{
			if (stage.StageId == 0)
			{
				return "stages: stage 1..255";
			}
			if (stage.Ranks.Count == 0)
			{
				return $"stage {stage.StageId}: rangos vacíos";
			}
			if (stage.Ranks.Any(delegate(ChaosDungeonRank rank)
			{
				byte rank2 = rank.Rank;
				return (rank2 < 1 || rank2 > 5) ? true : false;
			}))
			{
				return $"stage {stage.StageId}: rango 1..5";
			}
			if (stage.Ranks.Select((ChaosDungeonRank rank) => rank.Rank).Distinct().Count() != stage.Ranks.Count)
			{
				return $"stage {stage.StageId}: rango repetido";
			}
			if (stage.Items.Any(delegate(ChristmasGift item)
			{
				int itemId = item.ItemId;
				return ((itemId <= 0 || itemId > 65535) ? true : false) || item.Weight < 0;
			}))
			{
				return $"stage {stage.StageId}: objetos: item 1..65535 y peso >= 0";
			}
			int itemCount = stage.ItemCount;
			if ((itemCount < 0 || itemCount > 10) ? true : false)
			{
				return $"stage {stage.StageId}: objetosPorPartida 0..10";
			}
		}
		return null;
	}

	public static ChaosDungeonStage? FindStage(ChaosDungeonConfig? config, byte stageId)
	{
		if ((object)config == null || !config.Active)
		{
			return null;
		}
		return config.Stages.FirstOrDefault((ChaosDungeonStage stage) => stage.StageId == stageId);
	}

	public static byte? ResolveRank(ChaosDungeonConfig? config, byte stageId, byte reportedRank)
	{
		ChaosDungeonStage chaosDungeonStage = FindStage(config, stageId);
		if ((object)chaosDungeonStage == null)
		{
			return null;
		}
		if (chaosDungeonStage.Ranks.Any((ChaosDungeonRank rank) => rank.Rank == reportedRank))
		{
			return reportedRank;
		}
		return chaosDungeonStage.Ranks.Min((ChaosDungeonRank rank) => rank.Rank);
	}

	public static StageReward? Reward(ChaosDungeonConfig? config, byte stageId, byte rank)
	{
		ChaosDungeonRank chaosDungeonRank = FindStage(config, stageId)?.Ranks.FirstOrDefault((ChaosDungeonRank definition) => definition.Rank == rank);
		if ((object)chaosDungeonRank == null)
		{
			return null;
		}
		return new StageReward(chaosDungeonRank.Exp, chaosDungeonRank.Gold);
	}

	public static IReadOnlyList<int> RollItems(ChaosDungeonStage stage, Func<double> unit)
	{
		List<int> list = new List<int>(stage.ItemCount);
		for (int i = 0; i < stage.ItemCount; i++)
		{
			ChristmasGift christmasGift = ChristmasEventRules.RollGift(stage.Items, unit);
			if ((object)christmasGift != null)
			{
				list.Add(christmasGift.ItemId);
			}
		}
		return list;
	}
}
