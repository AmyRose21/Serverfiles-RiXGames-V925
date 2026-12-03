namespace RakionServer.World.Domain;

public readonly record struct DeathReportResult(bool Processed, byte ScoreA, byte ScoreB);
