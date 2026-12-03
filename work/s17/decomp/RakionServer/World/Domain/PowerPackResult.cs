namespace RakionServer.World.Domain;

public static class PowerPackResult
{
	public const byte Ok = 0;

	public const byte Busy = 1;

	public const byte NoCash = 2;

	public const byte TooFarAhead = 3;

	public const byte DbError = 4;
}
