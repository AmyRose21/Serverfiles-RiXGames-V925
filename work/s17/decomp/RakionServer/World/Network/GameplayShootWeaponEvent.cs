namespace RakionServer.World.Network;

public readonly record struct GameplayShootWeaponEvent(GameplayEntityEvent Envelope, GameplayVector3 FirstVector, GameplayVector3 SecondVector, byte ShootType, byte Reserved0, byte Reserved1, byte Reserved2);
