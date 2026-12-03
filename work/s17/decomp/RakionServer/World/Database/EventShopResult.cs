namespace RakionServer.World.Database;

public readonly record struct EventShopResult(StorageMutationStatus Status, uint Balance = 0u, int RowId = 0, uint Keys = 0u);
