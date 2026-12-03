namespace RakionServer.World.Network;

public readonly record struct GameplaySyncAction
{
	public GameplayActionHeader Header { get; init; }

	public byte SourceEcho { get; init; }

	public byte LifeState { get; init; }

	public byte PlayerValueA { get; init; }

	public byte AnimatorValue { get; init; }

	public byte PlayerValueB { get; init; }

	public byte ControlMode { get; init; }

	public byte ControlDetail { get; init; }
}
