namespace RakionServer.World.Database;

public sealed record CharacterRenameResult(CharacterRenameStatus Status, int Cash = 0, string Name = "", int[]? Presents = null);
