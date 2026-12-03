namespace RakionServer.World.Domain;

public readonly record struct ParsHammerDecision(ParsHammerStatus Status, int NewLimitTime = 0, int PeriodStart = 0);
