namespace RakionServer.World.Network;

public readonly record struct GameplayHoldAttackEvent(GameplayEntityEvent Envelope, uint EntityWord, byte EntityIndex, byte EntitySubIndex, ushort Reserved0, uint Argument, byte ActorIndex, byte ActorSubIndex, ushort Reserved1);
