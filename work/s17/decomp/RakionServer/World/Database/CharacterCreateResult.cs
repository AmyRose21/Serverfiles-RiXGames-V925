namespace RakionServer.World.Database;

public sealed record CharacterCreateResult(CharacterCreateStatus Status, CharacterInfo? Character = null);
