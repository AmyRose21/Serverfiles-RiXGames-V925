namespace RakionServer.World;

public readonly record struct GachaOutcome(byte Status, int Prize = 0, int[]? Fillers = null);
