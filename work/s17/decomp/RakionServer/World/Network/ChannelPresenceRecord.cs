using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public readonly record struct ChannelPresenceRecord(string Name, byte Level, byte SubStatus, int ClanId, ClanEmblem Emblem = default(ClanEmblem));
