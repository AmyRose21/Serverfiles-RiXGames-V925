namespace RakionServer.World.Domain;

public sealed record TutorialQuestDefinition(int Id, string Description, string Info, string Position, uint Exp, uint Gold, uint EventPoint);
