namespace RakionServer.World.Database;

public sealed record ParsHammerCommand(int UserId, StorageItem Weapon, bool Renewable, StorageItem Hammer, int HammerPeriodMinutes);
