namespace RakionServer.World.Network;

public readonly record struct GameplayMoveAction
{
	public GameplayActionHeader Header { get; init; }

	public ushort DeltaMilliseconds { get; init; }

	public byte SourceEcho { get; init; }

	public PlayerActionState State { get; init; }

	public byte ActionCode { get; init; }

	public short PositionX { get; init; }

	public short PositionY { get; init; }

	public short PositionZ { get; init; }

	public short AngleWord { get; init; }

	public byte AngleByte { get; init; }

	public short ViewRotationX { get; init; }

	public short ViewRotationY { get; init; }

	public short ViewRotationZ { get; init; }
}
