namespace RakionServer.World.BotEngine;

internal readonly record struct BotEngineHello(uint ProcessId, BotEngineProtocol.Capability Capabilities, ushort ProtocolVersion);
