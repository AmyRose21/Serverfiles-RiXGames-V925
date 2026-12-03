using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record AchievementAccountState(long Gold, long EventPoints = 0L, int Bags = 0, IReadOnlyList<int>? CreatureLevels = null);
