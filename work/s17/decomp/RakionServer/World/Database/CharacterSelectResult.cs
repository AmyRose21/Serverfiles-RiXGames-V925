namespace RakionServer.World.Database;

public sealed record CharacterSelectResult(CharacterSelectStatus Status, CharacterInfo? Character = null);
