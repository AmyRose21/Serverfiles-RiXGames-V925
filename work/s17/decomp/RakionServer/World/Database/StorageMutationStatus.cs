namespace RakionServer.World.Database;

public enum StorageMutationStatus : byte
{
	Success = 0,
	InsufficientFunds = 1,
	NoSpace = 2,
	Failed = 3,
	InvalidCouponItem = 20,
	CouponNotForCurrency = 21,
	CouponDefinitionMissing = 22,
	LimitedSoldOut = 23
}
