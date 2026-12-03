namespace RakionServer.World.Database;

public sealed record StatAllocationResult(byte Status, ushort Stat = 0, ushort LevelPoints = 0, ushort PowerLevelPoints = 0, ushort StatBuff = 0);
