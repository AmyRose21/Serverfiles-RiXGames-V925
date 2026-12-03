namespace RakionServer.World.Domain;

public readonly record struct CharacterDeleteContext(byte Level, bool Used, int AgeDays, bool Active, bool KeyIsRecent, string StoredKey);
