namespace RakionServer.World.Database;

public sealed record ExtractCommand(int UserId, StorageItem Consumable, StorageItem Source, StorageItem Target);
