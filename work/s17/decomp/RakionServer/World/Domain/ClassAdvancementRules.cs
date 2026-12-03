using System.Linq;

namespace RakionServer.World.Domain;

public static class ClassAdvancementRules
{
	public const byte Stage = 66;

	public const byte RequiredLevel = 99;

	public const uint RequiredWins = 1000u;

	public const int RequiredSRanks = 50;

	public const uint GoldCost = 2000u;

	public const byte Advanced = 1;

	public const byte RankS = 5;

	public static ClassAdvanceRefusal Check(ClassAdvanceCandidate c)
	{
		if (c.Class >= 5)
		{
			return ClassAdvanceRefusal.Dualist;
		}
		if (c.Advance != 0)
		{
			return ClassAdvanceRefusal.AlreadyAdvanced;
		}
		if (c.Level < 99)
		{
			return ClassAdvanceRefusal.Level;
		}
		if (c.Wins < 1000)
		{
			return ClassAdvanceRefusal.Wins;
		}
		if (c.SRanks < 50)
		{
			return ClassAdvanceRefusal.SRanks;
		}
		if (c.Gold < 2000)
		{
			return ClassAdvanceRefusal.Gold;
		}
		return ClassAdvanceRefusal.None;
	}

	public static int CountSRanks(byte[]? stageRanks)
	{
		return stageRanks?.Count((byte rank) => rank == 5) ?? 0;
	}
}
