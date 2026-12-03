namespace RakionServer.World.Database;

public sealed record LotteryPurchaseResult(LotteryPurchaseStatus Status, int Round, int Gold, int Cash);
