namespace RakionServer.World.Domain;

public readonly record struct PlayerAttackWindow(uint Sequence, long OpensAtMs, long ClosesAtMs);
