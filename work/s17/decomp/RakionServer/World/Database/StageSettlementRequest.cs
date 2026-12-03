using System;
using System.Collections.Generic;
using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public sealed record StageSettlementRequest(StageRunIdentity Identity, StageResultAward Award, CharacterProgressionState Before, CharacterProgressionState After, uint GoldBefore, uint GoldAfter)
{
	public IReadOnlyList<CellProgressionChange> Cells { get; init; } = Array.Empty<CellProgressionChange>();

}
