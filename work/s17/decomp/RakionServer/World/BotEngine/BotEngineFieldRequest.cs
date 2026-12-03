namespace RakionServer.World.BotEngine;

internal sealed record BotEngineFieldRequest(uint FieldId, ushort MaximumBots, byte MapId, byte Mode, string WorldName);
