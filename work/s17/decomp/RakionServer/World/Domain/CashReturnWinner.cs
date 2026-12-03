namespace RakionServer.World.Domain;

public readonly record struct CashReturnWinner(int Place, int UserId, string Name, long Spent, int Refund);
