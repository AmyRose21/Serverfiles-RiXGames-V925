namespace RakionServer.World.Domain;

public readonly record struct ZombieRespawn(byte Seat, BotVector Position, long DueMs);
