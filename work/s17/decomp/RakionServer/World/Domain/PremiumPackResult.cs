namespace RakionServer.World.Domain;

public static class PremiumPackResult
{
	public const byte Ok = 0;

	public const byte DbError = 1;

	public const byte Busy = 2;

	public const byte NoCash = 3;

	public const byte AlreadyApplied = 4;

	public const byte Invalid = 5;
}
