namespace RakionServer.World.Domain;

public static class DyeRules
{
	public const byte DyeType = 23;

	public const int RemoverId = 18000;

	public static uint Color(int dyeItemId, uint requested)
	{
		if (dyeItemId != 18000)
		{
			return requested;
		}
		return 0u;
	}
}
