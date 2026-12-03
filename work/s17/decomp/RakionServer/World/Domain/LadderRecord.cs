namespace RakionServer.World.Domain;

public readonly record struct LadderRecord(byte Level, uint Points, ushort Wins, ushort Losses, ushort Draws, ushort Disconnects, short Streak, uint Ranking)
{
	public static LadderRecord New => new LadderRecord(1, 0u, 0, 0, 0, 0, 0, 0u);

	public byte RankSymbol => LadderRules.RankSymbol(Level);

	public int Matches => Wins + Losses + Draws;
}
