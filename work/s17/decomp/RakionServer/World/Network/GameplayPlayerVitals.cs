namespace RakionServer.World.Network;

public readonly record struct GameplayPlayerVitals(GameplayEntityEvent Envelope, uint PlayerId, float Hp, float Ap);
