namespace RakionServer.World.Network;

public readonly record struct GameplayShootShurikenEvent(GameplayEntityEvent Envelope, GameplayVector3 FirstVector, GameplayVector3 SecondVector, byte ProjectileCount, byte Variant, ushort Reserved);
