using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class EquipmentCombatRules
{
	public const int SummedSlots = 11;

	public const int FreezeDurationMs = 2000;

	public const int SlowDurationMs = 4000;

	public const float SlowFactor = 0.7f;

	public const int FearDurationMs = 3000;

	private const int ItemModeOption = 6;

	private const int BasicStageOption = 12;

	private static readonly int[] StatGemValues = new int[5] { 1, 3, 6, 8, 10 };

	public static bool IsBasicMode(ReadOnlySpan<byte> options)
	{
		if (options.Length <= 6 || options[6] != 1)
		{
			if (options.Length > 12)
			{
				return options[12] != 0;
			}
			return false;
		}
		return true;
	}

	public static EquipmentCombatBonus Resolve(IEnumerable<EquippedRow> rows)
	{
		int num = 0;
		int num2 = 0;
		int num3 = 0;
		double num4 = 0.0;
		double num5 = 0.0;
		double num6 = 0.0;
		double num7 = 0.0;
		foreach (EquippedRow row in rows)
		{
			ushort[] array = row.Sockets ?? Array.Empty<ushort>();
			foreach (ushort num8 in array)
			{
				switch (num8)
				{
				case 15336:
					num7 += 0.012;
					continue;
				case 15337:
					num4 += 0.006;
					continue;
				case 15339:
					num5 += 0.012;
					continue;
				}
				int num9 = (num8 - 1) % 5 + 1;
				switch ((num8 - 1) / 5 * 5 + 1)
				{
				case 15101:
					num2 += StatGemValues[num9 - 1];
					break;
				case 15106:
					num3 += StatGemValues[num9 - 1];
					break;
				case 15301:
					num7 += 0.002 * (double)num9;
					break;
				case 15306:
					num4 += 0.001 * (double)num9;
					break;
				case 15311:
					num6 += 0.003 * (double)num9;
					break;
				case 15316:
					num5 += 0.002 * (double)num9;
					break;
				}
			}
			byte[] array2 = row.Grade?.Options ?? Array.Empty<byte>();
			for (int j = 0; j + 1 < array2.Length; j += 2)
			{
				switch (array2[j])
				{
				case 0:
					num += array2[j + 1];
					break;
				case 5:
					num2 += array2[j + 1] * 2;
					break;
				case 6:
					num3 += array2[j + 1] * 2;
					break;
				}
			}
		}
		return new EquipmentCombatBonus(num, num2, num3, num4, num5, num6, num7);
	}

	public static bool RollFear(EquipmentCombatBonus bonus, Func<int, int> random)
	{
		if (bonus.Fear > 0.0)
		{
			return (double)random(1000) < 1000.0 * bonus.Fear;
		}
		return false;
	}

	public static GemHitEffect RollHit(EquipmentCombatBonus bonus, Func<int, int> random)
	{
		if (bonus.Slow > 0.0 && (double)random(1000) < 1000.0 * bonus.Slow)
		{
			return GemHitEffect.Slow;
		}
		if (bonus.Freeze > 0.0 && (double)random(1000) < 1000.0 * bonus.Freeze)
		{
			return GemHitEffect.Freeze;
		}
		return GemHitEffect.None;
	}

	public static int Lifesteal(EquipmentCombatBonus bonus, int damage)
	{
		return (int)Math.Round((double)damage * bonus.Lifesteal, MidpointRounding.AwayFromZero);
	}
}
