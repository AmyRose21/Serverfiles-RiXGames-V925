namespace RakionServer.World.Network;

public readonly record struct GameplayBadPingStatus(uint Sequence, byte SourceSeat, byte PlayerSeat, bool IsBad);
