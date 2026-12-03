using System;
using System.Collections.Generic;
using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public sealed record GamePointSettlementRequest(GamePointIdentity Identity, GamePointAward Award, CharacterProgressionState Before, CharacterProgressionState After)
{
	public IReadOnlyList<CellProgressionChange> Cells { get; init; } = Array.Empty<CellProgressionChange>();

}
