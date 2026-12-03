namespace RakionServer.World.Database;

public sealed record StageRankClearResult(StageEntitlementStatus Status, int Gold = 0, int Cash = 0, int[]? Presents = null);
