using System.Collections.Generic;
using RakionServer.World.Database;

namespace RakionServer.World.Network;

public sealed record PlayerDetail925(string Name, byte Class, byte Level, byte Advance, int Exp, uint CreatedUnix, IReadOnlyList<byte> StageRanks, int TotalRank, int ClassRank, int Win, int Lose, int Draw, ZombieRecord925 Zombie = default(ZombieRecord925));
