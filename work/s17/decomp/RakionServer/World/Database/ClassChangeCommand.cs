namespace RakionServer.World.Database;

public sealed record ClassChangeCommand(int UserId, int CharacterId, StorageItem Consumable, byte CurrentClass, byte NewClass);
