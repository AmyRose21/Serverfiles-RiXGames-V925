using System;
using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public readonly record struct StageSettlementResult(StageSettlementStatus Status, byte LevelBefore, CharacterProgressionState Progression, uint Gold, byte BestRank)
{
	public int LevelUps => Math.Max(0, Progression.Level - LevelBefore);
}
