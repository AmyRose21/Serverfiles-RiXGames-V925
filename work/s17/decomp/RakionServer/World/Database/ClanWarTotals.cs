using System.Collections.Generic;

namespace RakionServer.World.Database;

public sealed record ClanWarTotals(IReadOnlyDictionary<int, uint> ClanPoints, IReadOnlyDictionary<int, uint> MemberPoints);
