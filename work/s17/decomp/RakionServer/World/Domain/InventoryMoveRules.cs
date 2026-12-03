namespace RakionServer.World.Domain;

public static class InventoryMoveRules
{
	public const byte BoxSlotCount = 120;

	public const byte ActiveSlotCount = 23;

	public static bool IsCoordinateValid(byte type, byte slot)
	{
		if (type != 0)
		{
			return slot < 23;
		}
		return slot < 120;
	}
}
