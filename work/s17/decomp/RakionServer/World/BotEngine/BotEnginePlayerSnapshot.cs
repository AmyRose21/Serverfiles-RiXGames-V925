namespace RakionServer.World.BotEngine;

internal readonly record struct BotEnginePlayerSnapshot(uint BotId, bool Ready, bool Alive, float X, float Y, float Z, float RotationX, float RotationY, float RotationZ, float Hp);
