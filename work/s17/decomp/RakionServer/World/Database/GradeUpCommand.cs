using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public sealed record GradeUpCommand(int UserId, StorageItem Tool, StorageItem Target, ItemGrade Expected, GradeUpDecision Decision);
