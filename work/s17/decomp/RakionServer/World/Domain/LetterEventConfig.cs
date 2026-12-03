using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record LetterEventConfig(bool Active, int PointsPerBox, int DropChance, IReadOnlyList<LetterDef> Letters, IReadOnlyList<WordDef> Words, int? PowerPointsPerBox = null)
{
	public int BoxPointsFor(bool powerUser)
	{
		if (!powerUser)
		{
			return PointsPerBox;
		}
		return PowerPointsPerBox ?? PointsPerBox;
	}
}
