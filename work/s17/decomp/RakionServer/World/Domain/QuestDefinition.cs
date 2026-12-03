namespace RakionServer.World.Domain;

public sealed record QuestDefinition(int Id, string Description, byte Type, int Condition, byte LimitTimeHours, uint Exp, uint Gold, uint EventPoint, int Constant);
