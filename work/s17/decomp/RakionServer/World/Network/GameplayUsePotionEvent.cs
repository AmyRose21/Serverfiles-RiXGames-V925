namespace RakionServer.World.Network;

public readonly record struct GameplayUsePotionEvent(GameplayEntityEvent Envelope, int PotionKind, int Argument);
