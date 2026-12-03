namespace RakionServer.World.Domain;

public static class ItemChangeRules
{
	public const int Product = 10083;

	public const byte Archer = 1;

	public const byte Dualist = 5;

	public static byte? ClassOf(byte classMask)
	{
		return classMask switch
		{
			1 => 0, 
			2 => (byte)1, 
			4 => (byte)2, 
			8 => (byte)3, 
			16 => (byte)4, 
			32 => (byte)5, 
			_ => null, 
		};
	}

	public static int? Candidate(int itemId, byte ownClass, byte type, byte targetClass)
	{
		if (ownClass >= 5 || targetClass >= 5 || ownClass == targetClass || type > 5)
		{
			return null;
		}
		int num = type switch
		{
			4 => 200, 
			5 => -200, 
			_ => 0, 
		};
		int num2 = itemId + ((ownClass == 1) ? num : 0) + (targetClass - ownClass) * 1000 + ((targetClass == 1) ? num : 0);
		if (num2 <= 0 || num2 > 65535)
		{
			return null;
		}
		return num2;
	}
}
