namespace RakionServer.World.Network;

public readonly record struct GameplayMapNpcCreateRequest(uint Sequence, byte SourceSeat, byte TargetSeat, byte EntityKind, byte MapIndex);
