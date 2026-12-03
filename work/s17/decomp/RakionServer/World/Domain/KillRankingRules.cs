namespace RakionServer.World.Domain;

public static class KillRankingRules
{
	public static bool IsCredited(byte mode, int victimSeat, int killerSeat, bool victimHuman, bool killerHuman)
	{
		if (victimHuman && killerHuman)
		{
			return QuestProgressRules.IsCreditedKill(mode, victimSeat, killerSeat);
		}
		return false;
	}

	public static uint Rank(uint value, int strictlyAhead)
	{
		if (value != 0)
		{
			return checked((uint)strictlyAhead + 1);
		}
		return 0u;
	}
}
