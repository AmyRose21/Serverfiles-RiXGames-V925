namespace RakionServer.World.Database;

public sealed record StorageItem(int Id, int ItemId, int Level, int Cell, int LimitTime = 0, int PeriodStart = 0, bool Posted = false, int Appearance = 0, long Exp = 0L, uint DyeColor = 0u);
