using System.Collections.Generic;

namespace RakionServer.World.Database;

public sealed record ClanWarSide(int ClanId, int Win, int Lose, int Draw, int Exp, IReadOnlyList<int> UserIds);
