namespace RakionServer.World.Network;

public readonly record struct GameplaySetWeaponEvent(GameplayEntityEvent Envelope, int WeaponSelector, int Argument);
