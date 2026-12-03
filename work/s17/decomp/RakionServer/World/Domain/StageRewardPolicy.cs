using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class StageRewardPolicy
{
	public static StageReward Calculate(StageContentDefinition stage, byte rank, byte previousBestRank)
	{
		if (stage.UseTicket)
		{
			previousBestRank = 0;
		}
		bool flag = ((rank < 1 || rank > 5) ? true : false);
		if (flag || rank <= previousBestRank)
		{
			return default(StageReward);
		}
		if (stage.Ranks.Count == 0)
		{
			return default(StageReward);
		}
		StageRankDefinition stageRankDefinition = FindRank(stage.Ranks, rank);
		if (previousBestRank == 0)
		{
			return new StageReward(stageRankDefinition.Exp, stageRankDefinition.Gold);
		}
		StageRankDefinition stageRankDefinition2 = FindRank(stage.Ranks, previousBestRank);
		return new StageReward((stageRankDefinition.Exp > stageRankDefinition2.Exp) ? (stageRankDefinition.Exp - stageRankDefinition2.Exp) : 0u, (stageRankDefinition.Gold > stageRankDefinition2.Gold) ? (stageRankDefinition.Gold - stageRankDefinition2.Gold) : 0u);
	}

	public static uint CellExp(uint stageExp, bool equipped, bool expBonusActive)
	{
		if (!equipped)
		{
			return 0u;
		}
		uint num = stageExp / 3;
		if (!expBonusActive)
		{
			return num;
		}
		checked
		{
			return num + unchecked(num / 2);
		}
	}

	private static StageRankDefinition FindRank(IReadOnlyList<StageRankDefinition> ranks, byte rank)
	{
		foreach (StageRankDefinition rank2 in ranks)
		{
			if (rank2.Rank == rank)
			{
				return rank2;
			}
		}
		throw new ArgumentException($"Clasificación {rank} ausente en el catálogo del stage.");
	}
}
