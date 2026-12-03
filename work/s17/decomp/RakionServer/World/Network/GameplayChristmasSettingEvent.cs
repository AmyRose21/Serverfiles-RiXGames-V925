namespace RakionServer.World.Network;

public readonly record struct GameplayChristmasSettingEvent(GameplayEntityEvent Envelope, byte Kind, GameplayVector3 Position);
