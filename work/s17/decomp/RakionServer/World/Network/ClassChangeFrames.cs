namespace RakionServer.World.Network;

public static class ClassChangeFrames
{
	public const byte Success = 0;

	public const byte Failed = 1;

	public static byte[] Result(byte status, byte slot, byte oldClass, byte newClass)
	{
		return new byte[6] { 189, 0, status, slot, oldClass, newClass };
	}
}
