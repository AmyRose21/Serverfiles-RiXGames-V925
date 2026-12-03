namespace RakionServer.World.Domain;

public sealed record AchievementDefinition(int Index, int Id, int Category, string Title, string Description, int TargetCount, int Points, int Visible, int EffectId, int OnlySame, int Type, string Terms1, string Terms2);
