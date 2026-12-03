namespace RakionServer.World.Domain;

public readonly record struct AdminNoticeRecipient(byte Status, string CharacterName, bool InField, bool HasFieldSecondary);
