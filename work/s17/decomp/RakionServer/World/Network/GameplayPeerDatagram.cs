namespace RakionServer.World.Network;

public readonly record struct GameplayPeerDatagram(GameplayPeerDatagramKind Kind, ushort Type, uint Sequence, byte SourceSeat);
