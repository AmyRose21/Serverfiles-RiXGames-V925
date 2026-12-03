using System;

namespace RakionServer.World.Domain;

public static class StageRankPolicy
{
	public static byte Calculate(StageContentDefinition stage, uint metric)
	{
		bool flag = stage.Goal == "time attack";
		bool flag2 = !flag;
		if (flag2)
		{
			bool flag3;
			switch (stage.Goal)
			{
			case "butchery":
			case "survival":
			case "guard":
			case "chaosdungeon":
				flag3 = true;
				break;
			default:
				flag3 = false;
				break;
			}
			flag2 = !flag3;
		}
		if (flag2)
		{
			throw new ArgumentException("Goal de stage desconhecido: " + stage.Goal + ".");
		}
		foreach (StageRankDefinition rank in stage.Ranks)
		{
			if (flag ? (metric <= rank.Threshold) : (metric >= rank.Threshold))
			{
				return rank.Rank;
			}
		}
		return 0;
	}

	public static uint TruncatePercentage(float current, float total)
	{
		if (!(current <= 0f) && !(total <= 0f))
		{
			return checked((uint)(current / total * 100f));
		}
		return 0u;
	}
}
