namespace RakionServer.World.Database;

public sealed record StorageGrant(int ItemId, int? Cell, int LimitTime = 0, int PeriodStart = 0);
