namespace RakionServer.World.Database;

public enum CharacterRenameStatus : byte
{
	Success = 0,
	DuplicateName = 1,
	InsufficientCash = 2,
	Failed = 11,
	InvalidCouponItem = 20,
	CouponNotForCash = 21,
	CouponDefinitionMissing = 22
}
