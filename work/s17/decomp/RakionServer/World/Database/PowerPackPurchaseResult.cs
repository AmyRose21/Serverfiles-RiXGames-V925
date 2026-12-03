using System;

namespace RakionServer.World.Database;

public sealed record PowerPackPurchaseResult(byte Status, DateTime Ends = default(DateTime), int Cash = 0, bool Extended = false);
