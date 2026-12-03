namespace RakionServer.World.Database;

public enum PowerUserPurchaseStatus : byte
{
	Success = 0,
	Failed = 1,
	InProgress = 2,
	InsufficientCash = 3,
	InvalidCouponItem = 20,
	CouponNotForCash = 21,
	CouponDefinitionMissing = 22
}
