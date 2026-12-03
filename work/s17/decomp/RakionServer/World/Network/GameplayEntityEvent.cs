namespace RakionServer.World.Network;

public readonly record struct GameplayEntityEvent(uint Sequence, byte TransportSourceSeat, byte SenderSeat, byte Route, byte PrimaryEntitySeat, byte SecondaryEntitySeat, uint EventId, int PayloadLength);
