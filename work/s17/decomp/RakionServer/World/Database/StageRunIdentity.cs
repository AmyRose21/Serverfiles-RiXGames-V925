using System;

namespace RakionServer.World.Database;

public readonly record struct StageRunIdentity(Guid RunId, int CharacterId, int GameInfoId, byte StageId);
