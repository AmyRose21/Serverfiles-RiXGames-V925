using System;
using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public readonly record struct GamePointSettlementResult(GamePointSettlementStatus Status, byte LevelBefore, CharacterProgressionState Progression)
{
	public int LevelUps => Math.Max(0, Progression.Level - LevelBefore);
}
