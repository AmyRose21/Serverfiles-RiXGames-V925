using System.Collections.Generic;

namespace RakionServer.World.Network;

public readonly record struct GameplayMapItemSnapshot(uint Sequence, byte SourceSeat, IReadOnlyList<GameplayMapItemState> Items);
