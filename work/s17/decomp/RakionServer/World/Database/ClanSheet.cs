using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public sealed record ClanSheet(int Id, string Name, string Master, int Members, uint Rank, uint Win, uint Lose, uint Draw, uint Exp, ClanEmblem Emblem, string Notice, string Intro, uint Point = 0u);
