namespace RakionServer.World.Domain;

public sealed record SubAchievementDefinition(int Id, string Description, int TargetCount, int OnlySame, int Type, string Terms1, string Terms2);
