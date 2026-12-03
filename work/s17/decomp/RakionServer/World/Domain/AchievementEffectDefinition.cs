namespace RakionServer.World.Domain;

public sealed record AchievementEffectDefinition(int Id, string Description, decimal Basic, decimal Range, decimal Special, decimal Grip, decimal CellDestruction, decimal MaxEnergy, decimal MaxArmor, decimal AttackSpeed, decimal MoveSpeed, decimal MaxCellPoint);
