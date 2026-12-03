namespace RakionServer.World.Domain;

public enum MatchLifecycleEvent : byte
{
	None,
	EngageStarted,
	RoundTimedOut,
	NextRoundStarted,
	MatchEnded
}
