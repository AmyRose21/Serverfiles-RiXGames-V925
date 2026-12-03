namespace RakionServer.World.Domain;

public sealed record StageRankDefinition(byte Rank, uint Threshold, uint Exp, uint Gold, decimal Multiplier);
