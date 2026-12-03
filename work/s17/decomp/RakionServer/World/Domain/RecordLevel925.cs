using System;

namespace RakionServer.World.Domain;

public static class RecordLevel925
{
	public const int CreatureMinLevel = 1;

	public const int CreatureMaxLevel = 99;

	public static bool IsCreature(int itemId)
	{
		if (itemId >= 8000)
		{
			return itemId <= 8999;
		}
		return false;
	}

	public static byte Wire(int itemId, int storedLevel)
	{
		if (!IsCreature(itemId))
		{
			return (byte)Math.Clamp(storedLevel, 0, 255);
		}
		return (byte)Math.Clamp(storedLevel, 1, 99);
	}

	public static int InitialLevel(int itemId)
	{
		return IsCreature(itemId) ? 1 : 0;
	}
}
