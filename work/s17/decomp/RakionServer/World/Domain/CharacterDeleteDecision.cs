using RakionServer.World.Database;

namespace RakionServer.World.Domain;

public readonly record struct CharacterDeleteDecision(CharacterDeleteAction Action, CharacterDeleteResult Result);
