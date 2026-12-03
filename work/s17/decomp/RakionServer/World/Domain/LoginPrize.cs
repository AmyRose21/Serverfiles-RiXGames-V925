namespace RakionServer.World.Domain;

public readonly record struct LoginPrize(LoginPrizeKind Kind, int Amount, int ItemId = 0);
