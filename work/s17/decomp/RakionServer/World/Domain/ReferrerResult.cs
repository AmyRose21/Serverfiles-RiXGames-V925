namespace RakionServer.World.Domain;

public static class ReferrerResult
{
	public const byte Registered = 0;

	public const byte NameTooLong = 1;

	public const byte TryAgain = 2;

	public const byte NoSuchCharacter = 3;

	public const byte Yourself = 4;

	public const byte AlreadyRegistered = 5;
}
