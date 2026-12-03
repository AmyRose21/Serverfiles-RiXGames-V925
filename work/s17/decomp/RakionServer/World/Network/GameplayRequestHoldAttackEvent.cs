namespace RakionServer.World.Network;

public readonly record struct GameplayRequestHoldAttackEvent(GameplayEntityEvent Envelope, uint EntityWord, byte EntityIndex, byte EntitySubIndex, ushort Reserved, float MaximumDistance, uint Argument);
