namespace RakionServer.World.Domain;

public readonly record struct ZombieRoundOutcome(int CharacterId, bool Won, bool AsZombie, byte Infections);
