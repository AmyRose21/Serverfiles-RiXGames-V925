namespace RakionServer.World.Domain;

public static class ClanWarRules
{
	public const int MinPlayersPerTeam = 3;

	public const byte ShortageStatus = 4;

	public static byte? TeamFor(int clanId, int teamAClan, int teamBClan)
	{
		if (clanId <= 0)
		{
			return null;
		}
		if (clanId == teamAClan)
		{
			return 0;
		}
		if (clanId == teamBClan)
		{
			return (byte)1;
		}
		if (teamAClan <= 0)
		{
			return 0;
		}
		if (teamBClan <= 0)
		{
			return (byte)1;
		}
		return null;
	}

	public static RoomJoinStatus JoinStatus(int clanId, int teamAClan, int teamBClan)
	{
		if (clanId > 0)
		{
			if (TeamFor(clanId, teamAClan, teamBClan).HasValue)
			{
				return RoomJoinStatus.Success;
			}
			return RoomJoinStatus.OtherClanPreparing;
		}
		return RoomJoinStatus.NoClan;
	}

	public static bool CanStart(int teamA, int teamB, int teamAClan, int teamBClan, int masterAuthority)
	{
		if (masterAuthority < 2)
		{
			if (teamA >= 3 && teamB >= 3 && teamAClan > 0 && teamBClan > 0)
			{
				return teamAClan != teamBClan;
			}
			return false;
		}
		return true;
	}

	public static bool IsSettleable(int teamAClan, int teamBClan)
	{
		if (teamAClan > 0 && teamBClan > 0)
		{
			return teamAClan != teamBClan;
		}
		return false;
	}
}
