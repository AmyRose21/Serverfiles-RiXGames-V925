namespace RakionServer.World.Domain;

public enum FieldVoteStatus : byte
{
	Success,
	AlreadyActive,
	AlreadyVoted,
	TargetMismatch,
	Inactive,
	TargetCannotVote,
	PenaltyTableFull,
	MasterOnly,
	Pending,
	NotEnoughPlayers
}
