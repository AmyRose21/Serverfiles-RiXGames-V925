using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record AchievementSnapshot(IReadOnlyList<AchievementProgressEntry> Main, IReadOnlyList<AchievementProgressEntry> Sub, IReadOnlyList<AchievementCompletion> NewlyCompleted, IReadOnlyList<ushort> Recent, ushort Title, uint Points);
