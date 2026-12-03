namespace RakionServer.World.Database;

public sealed record CharacterStateClearResult(CharacterStateClearStatus Status, int Cash = 0, ushort LevelPoint = 0, ushort PowerLevelPoint = 0, int[]? Presents = null);
