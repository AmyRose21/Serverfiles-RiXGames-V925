namespace RakionServer.World.Network;

public readonly record struct ChannelMemberRecord(byte ChannelSlot, ushort SessionSlot, ChannelPresenceRecord Player);
