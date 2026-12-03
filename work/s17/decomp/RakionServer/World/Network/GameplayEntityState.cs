namespace RakionServer.World.Network;

public readonly record struct GameplayEntityState(uint Sequence, byte SourceSeat, ushort TimingOrState, byte EntityKind, byte Group, byte Index, short X, short Y, short Z, short Heading);
