namespace RakionServer.World.Network;

public readonly record struct GameplayAnimationAction
{
	public GameplayActionHeader Header { get; init; }

	public byte SourceEcho { get; init; }

	public PlayerAnimationKind Kind { get; init; }

	public byte Argument0 { get; init; }

	public byte Argument1 { get; init; }

	public byte Argument2 { get; init; }

	public bool HasExtendedPayload { get; init; }
}
