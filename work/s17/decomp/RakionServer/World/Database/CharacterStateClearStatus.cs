namespace RakionServer.World.Database;

public enum CharacterStateClearStatus : byte
{
	Success = 0,
	InsufficientCash = 1,
	NoAllocatedStats = 2,
	Failed = 11,
	InvalidCouponItem = 20,
	CouponNotForCash = 21,
	CouponDefinitionMissing = 22
}
