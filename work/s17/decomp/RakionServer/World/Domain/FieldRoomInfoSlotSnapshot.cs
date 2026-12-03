namespace RakionServer.World.Domain;

public readonly record struct FieldRoomInfoSlotSnapshot(ushort UserId, byte Status, byte Auth, byte Vote);
