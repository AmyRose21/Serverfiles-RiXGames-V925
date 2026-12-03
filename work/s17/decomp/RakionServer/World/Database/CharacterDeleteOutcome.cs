namespace RakionServer.World.Database;

public sealed record CharacterDeleteOutcome(CharacterDeleteResult Result, string AccountName = "", string CharacterName = "", string Email = "", string DeleteKey = "");
