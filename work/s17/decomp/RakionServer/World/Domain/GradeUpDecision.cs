namespace RakionServer.World.Domain;

public readonly record struct GradeUpDecision(byte Result, bool Upgraded, ItemGrade Grade, byte[] AddedOptions);
