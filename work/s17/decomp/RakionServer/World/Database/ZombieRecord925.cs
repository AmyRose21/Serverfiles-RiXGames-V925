namespace RakionServer.World.Database;

public readonly record struct ZombieRecord925(int Ranking, int Points, int SurvivorWins, int ZombieWins, int Losses)
{
	public static ZombieRecord925 Empty => default(ZombieRecord925);
}
