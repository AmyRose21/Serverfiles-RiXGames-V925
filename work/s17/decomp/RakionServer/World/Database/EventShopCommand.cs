namespace RakionServer.World.Database;

public readonly record struct EventShopCommand(int UserId, int ItemId, int Price, int Cell, int LimitTime = 0, int PeriodStart = 0);
