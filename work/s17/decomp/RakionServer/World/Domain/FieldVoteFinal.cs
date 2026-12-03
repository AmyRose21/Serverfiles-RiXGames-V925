namespace RakionServer.World.Domain;

public sealed record FieldVoteFinal(byte Result, byte Eligible, byte Yes, byte No, byte Abstain, byte TargetSeat, bool PenaltyApplied);
