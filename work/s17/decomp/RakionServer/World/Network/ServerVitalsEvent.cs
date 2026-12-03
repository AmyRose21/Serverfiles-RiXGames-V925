namespace RakionServer.World.Network;

public readonly record struct ServerVitalsEvent(byte SourceSeat, byte VictimSeat, uint Sequence);
