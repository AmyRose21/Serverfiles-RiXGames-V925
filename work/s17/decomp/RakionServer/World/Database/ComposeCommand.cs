namespace RakionServer.World.Database;

public sealed record ComposeCommand(int UserId, StorageItem Consumable, StorageItem Form, StorageItem Base);
