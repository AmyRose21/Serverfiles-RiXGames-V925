namespace RakionServer.World.Network;

public readonly record struct GameplayEventItemCollectEvent(GameplayEntityEvent Envelope, int CollectorId, int Argument);
