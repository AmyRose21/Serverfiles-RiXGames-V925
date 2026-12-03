namespace RakionServer.World.Network;

public readonly record struct GameplayActionHeader(ushort Type, uint Sequence, byte SourceSlot);
