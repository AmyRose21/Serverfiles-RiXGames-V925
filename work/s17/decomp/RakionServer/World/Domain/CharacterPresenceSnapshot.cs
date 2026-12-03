namespace RakionServer.World.Domain;

public readonly record struct CharacterPresenceSnapshot(byte Status, int GameInfoId, int CharacterId, byte SubStatus, string CharacterName, int ChannelId, int FieldId);
