using System;

namespace RakionServer.World.Domain;

public static class CharacterSlotPolicy
{
	public const byte DefaultSlots = 3;

	public const byte MaximumSlots925 = 6;

	public static byte MaximumSlots => 6;

	public static byte Normalize(int storedSlots)
	{
		return (byte)Math.Clamp(storedSlots, 3, MaximumSlots);
	}
}
