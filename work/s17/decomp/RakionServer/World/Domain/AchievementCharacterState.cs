using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record AchievementCharacterState(byte Class, byte Level, byte Advance, IReadOnlyList<byte> AttackStats, IReadOnlyList<byte> StageRanks, IReadOnlyList<byte> ItemGrades, IReadOnlyList<AchievementEquip>? Equipment = null);
