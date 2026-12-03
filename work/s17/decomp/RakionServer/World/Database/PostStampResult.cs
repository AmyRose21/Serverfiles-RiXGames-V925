using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public readonly record struct PostStampResult(PostStampStatus Status, ushort UsedToday);
