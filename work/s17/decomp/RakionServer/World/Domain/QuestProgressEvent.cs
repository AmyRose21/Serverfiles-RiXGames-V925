namespace RakionServer.World.Domain;

public readonly record struct QuestProgressEvent(QuestTrigger Trigger, byte Mode, int Subject)
{
	public static QuestProgressEvent Kill(byte mode, byte killerClass)
	{
		return new QuestProgressEvent(QuestTrigger.Kill, mode, killerClass);
	}

	public static QuestProgressEvent Win(byte mode, byte mapId)
	{
		return new QuestProgressEvent(QuestTrigger.Win, mode, mapId);
	}

	public static QuestProgressEvent ZombieHuntWin(bool asZombie, byte mapId)
	{
		return new QuestProgressEvent(asZombie ? QuestTrigger.ZombieWin : QuestTrigger.SurvivorWin, 9, mapId);
	}

	public static QuestProgressEvent StageRankS(byte stageId)
	{
		return new QuestProgressEvent(QuestTrigger.StageRankS, 0, stageId);
	}
}
