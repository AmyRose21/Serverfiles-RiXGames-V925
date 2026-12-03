namespace RakionServer.World;

public readonly record struct SocketOutcome(byte Result, ushort Value, bool Consumed);
