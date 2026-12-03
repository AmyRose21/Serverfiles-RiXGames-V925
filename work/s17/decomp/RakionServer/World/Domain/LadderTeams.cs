using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public sealed record LadderTeams<T>(IReadOnlyList<T> TeamA, IReadOnlyList<T> TeamB, byte? Map = null)
{
	public IEnumerable<T> All => TeamA.Concat(TeamB);
}
