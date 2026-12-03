namespace RakionServer.World.Database;

public sealed record ConnectionLogStart(int UserId, string UserName, int ServerId, string Ip, int Country);
