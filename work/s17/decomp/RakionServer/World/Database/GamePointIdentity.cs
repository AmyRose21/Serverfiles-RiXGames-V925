using System;

namespace RakionServer.World.Database;

public readonly record struct GamePointIdentity(Guid MatchId, byte Round, int CharacterId, int GameInfoId);
