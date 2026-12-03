using System;
using System.Collections.Generic;

namespace RakionServer.World.Database;

public sealed record ChatPersistenceState(DateTime MutedUntilUtc, IReadOnlyList<string> BlockedAccounts);
