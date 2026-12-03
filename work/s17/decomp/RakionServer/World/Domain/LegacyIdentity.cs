namespace RakionServer.World.Domain;

public static class LegacyIdentity
{
	private const int MaxBuddyNameLength = 11;

	private const int MaxCharacterNameLength = 12;

	public static bool IsValidBuddyName(string value)
	{
		return IsPrintableName(value, 11);
	}

	public static bool IsValidCharacterName(string value)
	{
		return IsPrintableName(value, 12);
	}

	private static bool IsPrintableName(string value, int maxLength)
	{
		if (value.Length < 1 || value.Length > maxLength)
		{
			return false;
		}
		foreach (char c in value)
		{
			if (c < '!' || c > '~')
			{
				return false;
			}
		}
		return true;
	}
}
