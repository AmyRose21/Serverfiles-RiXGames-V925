namespace RakionServer.World.Domain;

public static class ClassChangeRules
{
	public const int Product = 10082;

	public const byte Dualist = 5;

	public static bool IsValidChange(byte currentClass, byte newClass)
	{
		if (currentClass < 5 && newClass < 5)
		{
			return currentClass != newClass;
		}
		return false;
	}

	public static bool CanChange(byte currentClass, byte newClass, int equippedRows)
	{
		if (equippedRows == 0)
		{
			return IsValidChange(currentClass, newClass);
		}
		return false;
	}
}
