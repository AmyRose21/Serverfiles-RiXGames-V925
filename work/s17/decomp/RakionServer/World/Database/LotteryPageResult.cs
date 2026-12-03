using System.Collections.Generic;

namespace RakionServer.World.Database;

public sealed record LotteryPageResult(LotteryPageStatus Status, IReadOnlyList<LotteryTicket> Tickets);
