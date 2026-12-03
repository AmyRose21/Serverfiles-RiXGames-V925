using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record WordDef(IReadOnlyList<byte> Letters, int Points, int? PowerPoints = null)
{
	public int PointsFor(bool powerUser)
	{
		if (!powerUser)
		{
			return Points;
		}
		return PowerPoints ?? Points;
	}
}
