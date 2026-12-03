namespace RakionServer.World.Database;

public sealed record ClanMember(int UserId, string Account, string Name, byte Grade);
