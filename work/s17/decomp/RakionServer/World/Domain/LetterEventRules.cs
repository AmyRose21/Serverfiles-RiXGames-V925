using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public static class LetterEventRules
{
	public const int MaxWords = 3;

	public const int MaxLetters = 32;

	public static string? Validate(LetterEventConfig config)
	{
		bool flag = config.PointsPerBox < 0 || config.PowerPointsPerBox < 0;
		if (!flag)
		{
			int dropChance = config.DropChance;
			bool flag2 = ((dropChance < 0 || dropChance > 100) ? true : false);
			flag = flag2;
		}
		if (flag)
		{
			return "puntosPorCaja y puntosPorCajaPower >= 0 y probabilidadCaja 0..100";
		}
		if (config.Letters.Any((LetterDef letter) => letter.Id >= 32) || config.Letters.Select((LetterDef letter) => letter.Id).Distinct().Count() != config.Letters.Count)
		{
			return $"IDs de letra únicos y menores que {32}";
		}
		if (config.Words.Count > 3)
		{
			return $"como mucho {3} palabras";
		}
		HashSet<byte> ids = config.Letters.Select((LetterDef letter) => letter.Id).ToHashSet();
		if (config.Words.Any((WordDef word) => word.Letters.Count == 0 || word.Points < 0 || word.PowerPoints < 0 || word.Letters.Any((byte id) => !ids.Contains(id))))
		{
			return "cada palabra necesita letras definidas y puntos >= 0";
		}
		return null;
	}

	public static bool Drops(LetterEventConfig config, byte mode, Func<double> unit)
	{
		if (config.Active && mode != 0 && config.Letters.Any((LetterDef letter) => letter.WeightFor(mode) > 0))
		{
			return unit() * 100.0 < (double)config.DropChance;
		}
		return false;
	}

	public static byte? Roll(LetterEventConfig config, byte mode, Func<double> unit)
	{
		int num = config.Letters.Sum((LetterDef letter) => Math.Max(0, letter.WeightFor(mode)));
		if (num <= 0)
		{
			return null;
		}
		double num2 = Math.Min(unit(), 0.999999999) * (double)num;
		foreach (LetterDef letter in config.Letters)
		{
			num2 -= (double)Math.Max(0, letter.WeightFor(mode));
			if (num2 < 0.0)
			{
				return letter.Id;
			}
		}
		return config.Letters.Last((LetterDef letter) => letter.WeightFor(mode) > 0).Id;
	}

	public static LetterState Collect(LetterEventConfig config, LetterState state, byte letter, bool powerUser = false)
	{
		state = state with
		{
			Points = Add(state.Points, config.BoxPointsFor(powerUser)),
			Letters = (state.Letters | Bit(letter))
		};
		for (int i = 0; i < config.Words.Count; i++)
		{
			WordDef wordDef = config.Words[i];
			uint num = wordDef.Letters.Aggregate(0u, (uint acc, byte id) => acc | Bit(id));
			if ((state.Letters & num) == num)
			{
				state = state.WithWord(i, (ushort)Math.Min(65535, state.Word(i) + 1))with
				{
					Letters = (state.Letters & ~num),
					Points = Add(state.Points, wordDef.PointsFor(powerUser))
				};
			}
		}
		return state;
	}

	private static uint Bit(byte id)
	{
		return (uint)(1 << (id & 0x1F));
	}

	private static uint Add(uint points, int extra)
	{
		return (uint)Math.Min(2147483647L, points + Math.Max(0, extra));
	}
}
