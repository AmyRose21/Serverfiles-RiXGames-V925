namespace RakionServer.World.Domain;

public enum PlayerReadyTransition : byte
{
	Ignored,
	Waiting,
	Started,
	JoinedPlaying,
	JoinedRoundEnd
}
