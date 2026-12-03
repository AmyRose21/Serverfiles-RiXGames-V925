using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record StageRewardDefinition(int MapId, IReadOnlyList<int> ItemIds);
