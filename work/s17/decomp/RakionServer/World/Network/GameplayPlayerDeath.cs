namespace RakionServer.World.Network;

public readonly record struct GameplayPlayerDeath(GameplayEntityEvent Envelope, GameplayVector3 DeathVector);
