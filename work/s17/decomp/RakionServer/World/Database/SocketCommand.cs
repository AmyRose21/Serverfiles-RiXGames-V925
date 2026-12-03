using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public sealed record SocketCommand(int UserId, StorageItem Tool, StorageItem Target, int Index, SocketDecision Decision);
