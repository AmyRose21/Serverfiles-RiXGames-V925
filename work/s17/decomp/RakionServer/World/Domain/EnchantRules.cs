using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class EnchantRules
{
	public static byte ValidateSlots(byte target, byte catalyst, IReadOnlyList<byte> materials)
	{
		if (materials.Count > 3 || target == catalyst)
		{
			return 7;
		}
		HashSet<byte> hashSet = new HashSet<byte> { target, catalyst };
		foreach (byte material in materials)
		{
			if (!hashSet.Add(material))
			{
				return 7;
			}
		}
		return 0;
	}

	public static bool FitsTarget(byte enchantTarget, byte targetType)
	{
		return enchantTarget switch
		{
			1 => targetType <= 7 || targetType == 17, 
			2 => targetType == 8, 
			3 => targetType <= 8 || targetType == 17, 
			_ => false, 
		};
	}

	public static bool MaterialFits(byte enchantTarget, byte targetType)
	{
		if (enchantTarget != 0)
		{
			return FitsTarget(enchantTarget, targetType);
		}
		return true;
	}

	public static byte Roll(double successChance, double downgradeFactor, double successRoll, double downgradeRoll)
	{
		if (successRoll < successChance)
		{
			return 0;
		}
		double num = (1.0 - successChance) * downgradeFactor;
		if (!(downgradeRoll < num))
		{
			return 1;
		}
		return 2;
	}

	public static byte RollOriginal(IReadOnlyList<float> probabilities, float roll, int currentLevel)
	{
		int num = Math.Min(6, probabilities.Count);
		for (byte b = 0; b < num; b++)
		{
			float num2 = Math.Max(0f, probabilities[b]);
			if (roll < num2)
			{
				if (b != 5)
				{
					return b;
				}
				if (currentLevel >= 4)
				{
					return 1;
				}
				return 4;
			}
			roll -= num2;
		}
		return 6;
	}

	public static int Delta(byte result)
	{
		return result switch
		{
			0 => 1, 
			2 => -1, 
			3 => -2, 
			4 => -3, 
			_ => 0, 
		};
	}

	public static float OriginalRollValue(int sample)
	{
		if ((sample < 0 || sample > 32767) ? true : false)
		{
			throw new ArgumentOutOfRangeException("sample");
		}
		return (float)sample / 32767f;
	}
}
