namespace RakionServer.World.Database;

public sealed record ItemChangeCommand(int UserId, StorageItem Consumable, StorageItem Target, int NewItemId);
