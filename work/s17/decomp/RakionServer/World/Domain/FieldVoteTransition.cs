namespace RakionServer.World.Domain;

public sealed record FieldVoteTransition(FieldVoteStatus Status, bool Opened, FieldVoteFinal? Final);
