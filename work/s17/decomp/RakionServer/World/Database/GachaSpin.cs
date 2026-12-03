using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public sealed record GachaSpin(int UserId, string AccountId, GachaPayment Payment, int Price, int PrizeItemId = 0, int PrizeLimitDays = 0);
