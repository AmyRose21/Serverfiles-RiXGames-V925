namespace RakionServer.World.Network;

public readonly record struct GameplaySpawnChristmasBoxEvent(GameplayEntityEvent Envelope, GameplayVector3 Position, byte Kind, int Argument);
