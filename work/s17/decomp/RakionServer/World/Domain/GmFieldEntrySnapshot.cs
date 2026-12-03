namespace RakionServer.World.Domain;

public readonly record struct GmFieldEntrySnapshot(GmFieldEntryStatus Status, ushort FieldId, string RoomName = "", string CreatorCharacter = "");
