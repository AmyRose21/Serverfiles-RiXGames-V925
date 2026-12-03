namespace RakionServer.World.BotEngine;

internal readonly record struct BotEngineFrame(BotEngineProtocol.MessageType Type, uint CorrelationId, BotEngineProtocol.Status Status, byte[] Payload);
