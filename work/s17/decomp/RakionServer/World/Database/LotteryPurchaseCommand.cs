namespace RakionServer.World.Database;

public sealed record LotteryPurchaseCommand(int UserId, string AccountId, byte PaymentType, LotteryNumbers Numbers);
