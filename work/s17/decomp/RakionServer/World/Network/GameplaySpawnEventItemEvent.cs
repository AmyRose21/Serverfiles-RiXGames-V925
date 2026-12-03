namespace RakionServer.World.Network;

public readonly record struct GameplaySpawnEventItemEvent(GameplayEntityEvent Envelope, int EntityId, int Argument, byte Kind, byte OwnerId);
