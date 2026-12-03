namespace RakionServer.World.Network;

public readonly record struct GameplayPlayerDamage(GameplayEntityEvent Envelope, uint PlayerId, byte DamageType, byte DamageMotionType, ushort Reserved, float FirstDamageValue, float SecondDamageValue, GameplayVector3 FirstVector, GameplayVector3 SecondVector);
