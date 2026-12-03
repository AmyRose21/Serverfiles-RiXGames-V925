namespace RakionServer.World.Database;

public enum EntitlementPurchaseStatus : byte
{
	Success = 0,
	Failed = 1,
	InProgress = 2,
	LimitReached = 3,
	InsufficientCash = 4,
	InvalidCouponItem = 20,
	CouponNotForCash = 21,
	CouponDefinitionMissing = 22
}
