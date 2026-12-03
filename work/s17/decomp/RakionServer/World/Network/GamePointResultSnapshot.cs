using System.Collections.Generic;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public sealed record GamePointResultSnapshot(int FieldHandle, uint AwardedGold, int FieldSecondary, CharacterProgressionState Progression, uint Win, uint Lose, uint Draw, IReadOnlyList<GamePointCellState> Cells);
