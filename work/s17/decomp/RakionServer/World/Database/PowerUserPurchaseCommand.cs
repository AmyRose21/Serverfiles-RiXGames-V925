namespace RakionServer.World.Database;

public sealed record PowerUserPurchaseCommand(int UserId, string AccountId, byte Mode, int BasePrice, int BonusPoints, int DurationDays, CharacterPayment Payment);
