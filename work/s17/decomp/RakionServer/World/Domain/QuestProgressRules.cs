namespace RakionServer.World.Domain;

public static class QuestProgressRules
{
	public const int AnyKill = 99;

	public static ActiveQuest Register(QuestDefinition quest, long nowMarker)
	{
		return new ActiveQuest(quest.Id, 0, quest.Constant, nowMarker + (long)quest.LimitTimeHours * 60L);
	}

	public static bool Matches(QuestDefinition quest, QuestProgressEvent progress)
	{
		byte type = quest.Type;
		QuestTrigger trigger = progress.Trigger;
		switch (type)
		{
		case 1:
			if (trigger != QuestTrigger.Kill)
			{
				break;
			}
			return quest.Condition == 99 || (quest.Condition / 10 == progress.Mode && quest.Condition % 10 == progress.Subject);
		case 2:
			if (trigger != QuestTrigger.Win)
			{
				break;
			}
			return quest.Condition / 100 == progress.Subject && quest.Condition % 100 == progress.Mode;
		case 3:
			if (trigger != QuestTrigger.ZombieWin)
			{
				break;
			}
			goto IL_00be;
		case 4:
			if (trigger != QuestTrigger.SurvivorWin)
			{
				break;
			}
			goto IL_00be;
		case 5:
			{
				if (trigger != QuestTrigger.StageRankS)
				{
					break;
				}
				return quest.Condition / 100 == progress.Subject;
			}
			IL_00be:
			return quest.Condition / 100 == progress.Subject;
		}
		return false;
	}

	public static ActiveQuest? Advance(ActiveQuest active, QuestDefinition quest, QuestProgressEvent progress, long nowMarker)
	{
		if (active.QuestId != quest.Id || active.IsAccomplished || active.IsExpired(nowMarker) || !Matches(quest, progress))
		{
			return null;
		}
		return active with
		{
			Progress = active.Progress + 1
		};
	}

	public static bool IsCreditedKill(byte mode, int victimSeat, int killerSeat)
	{
		if (killerSeat != victimSeat)
		{
			if (mode != 2)
			{
				return victimSeat < 10 != killerSeat < 10;
			}
			return true;
		}
		return false;
	}

	public static long RewardLimitMarker(QuestReward reward, long nowMarker)
	{
		if (reward.LimitTime != 0)
		{
			return nowMarker + (long)reward.LimitTime * 60L;
		}
		return 0L;
	}
}
