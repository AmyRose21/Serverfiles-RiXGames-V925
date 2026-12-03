namespace RakionServer.World.Domain;

public readonly record struct AchievementProgressEntry(ushort Id, uint Progress, bool Completed);
