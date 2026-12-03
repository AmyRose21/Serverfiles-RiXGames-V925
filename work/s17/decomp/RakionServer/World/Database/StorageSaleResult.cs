namespace RakionServer.World.Database;

public sealed record StorageSaleResult(StorageMutationStatus Status, int Gold = 0, int Credit = 0, int ItemHandle = 0, byte Level = 0, long Experience = 0L);
