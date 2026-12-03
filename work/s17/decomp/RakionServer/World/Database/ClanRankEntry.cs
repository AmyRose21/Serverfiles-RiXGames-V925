using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public readonly record struct ClanRankEntry(uint Position, ClanEmblem Emblem, string Name);
