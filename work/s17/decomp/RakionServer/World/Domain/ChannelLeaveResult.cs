namespace RakionServer.World.Domain;

public readonly record struct ChannelLeaveResult(byte ChannelSlot, byte? NewOwnerSlot);
