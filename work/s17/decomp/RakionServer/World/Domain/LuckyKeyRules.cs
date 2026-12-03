namespace RakionServer.World.Domain;

public static class LuckyKeyRules
{
	public const int KingCreatureBox = 10194;

	public const int LuckyKey = 10195;

	public const int KeysPerBox = 1;

	public const int KeysPerSRank = 1;

	public static bool EarnsKey(byte stageRank)
	{
		return stageRank == 5;
	}
}
