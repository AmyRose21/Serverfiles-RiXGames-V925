namespace RakionServer.World.Network;

public readonly record struct GameplayEntityReferenceEvent(GameplayEntityEvent Envelope, int EntityId);
