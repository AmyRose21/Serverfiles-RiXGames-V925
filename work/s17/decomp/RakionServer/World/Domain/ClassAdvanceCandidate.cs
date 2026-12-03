namespace RakionServer.World.Domain;

public readonly record struct ClassAdvanceCandidate(byte Class, byte Advance, byte Level, uint Wins, int SRanks, uint Gold);
