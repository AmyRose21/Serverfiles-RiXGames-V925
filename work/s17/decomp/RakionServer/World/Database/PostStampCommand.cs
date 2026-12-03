namespace RakionServer.World.Database;

public sealed record PostStampCommand(int SenderUserId, int SenderCharacterId, string SenderName, byte SenderLevel, StorageItem Stamp, StorageItem Item, byte ItemPostType, string Recipient, string Note);
