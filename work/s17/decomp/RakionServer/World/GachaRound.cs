namespace RakionServer.World;

public sealed record GachaRound(int Chosen, int[] Fillers, int FirstPrize = 0, bool Redrawn = false);
