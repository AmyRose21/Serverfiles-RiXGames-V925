namespace RakionServer.World.Domain;

public readonly record struct GachaItem(int ItemId, byte Group, byte ClassMask, int LimitDays);
