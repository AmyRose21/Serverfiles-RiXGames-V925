namespace RakionServer.World.Database;

public sealed record StageLevelFreeResult(StageEntitlementStatus Status, int Gold = 0, int Cash = 0, uint MinuteMarker = 0u, int[]? Presents = null);
