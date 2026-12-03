using System;
using System.Collections.Generic;

namespace RakionServer.World.Database;

public sealed class EnchantConfig
{
	public readonly record struct Catalyzer(double BaseSuccess, double Decay, int LevelCap);

	private readonly Dictionary<int, Catalyzer> _catalyzers = new Dictionary<int, Catalyzer>();

	private readonly Dictionary<int, double> _highLevels = new Dictionary<int, double>();

	public double JewelFloor = 0.05;

	public double JewelBonus = 0.03;

	public double EventMult = 1.0;

	public double PuMult = 1.0;

	public double FloorMin = 0.05;

	public double CeilMax = 0.98;

	public double DowngradeLo = 0.12;

	public double DowngradeHi = 0.3;

	public int Version { get; set; } = 1;


	public bool UseOriginalOutcomes { get; set; } = true;


	public int CatalyzerCount => _catalyzers.Count;

	public void SetCatalyzer(int id, Catalyzer cat)
	{
		_catalyzers[id] = cat;
	}

	public bool TryGetCatalyzer(int id, out Catalyzer cat)
	{
		return _catalyzers.TryGetValue(id, out cat);
	}

	public void SetHighLevel(int level, double success)
	{
		_highLevels[level] = success;
	}

	public bool HasHighLevel(int level)
	{
		return _highLevels.ContainsKey(level);
	}

	public double SuccessChance(int catalyzerId, int curLevel, int j1, int j2, int j3, bool puActive)
	{
		if (!_catalyzers.TryGetValue(catalyzerId, out var value))
		{
			return 0.0;
		}
		float num = (float)j3 * (float)JewelFloor;
		float num2 = 1f - num;
		float num3 = (float)value.BaseSuccess;
		float num4 = (float)value.Decay;
		double num5 = (double)num2 * (double)num3 + (double)num;
		if (_highLevels.TryGetValue(curLevel, out var value2))
		{
			num5 = (double)num2 * value2 + (double)num;
		}
		else
		{
			for (int i = 1; i <= curLevel; i++)
			{
				num5 = (1.0 - (double)i * (double)num4) * (double)num2 * num5 + (double)num;
			}
		}
		if (UseOriginalOutcomes)
		{
			num5 = (float)num5;
		}
		if (!UseOriginalOutcomes)
		{
			num5 += (double)(j1 + j2) * JewelBonus;
		}
		num5 *= EventMult;
		if (puActive)
		{
			num5 *= PuMult;
		}
		if (!UseOriginalOutcomes)
		{
			return Math.Clamp(num5, FloorMin, CeilMax);
		}
		return (float)Math.Clamp(num5, 0.0, 1.0);
	}

	public double CreatureSuccessChance(int catalyzerId, int creatureLevel, int protectors, bool puActive, int bloodStains = 0)
	{
		if (!_catalyzers.TryGetValue(catalyzerId, out var value))
		{
			return 0.0;
		}
		int num = Math.Max(creatureLevel, 1);
		double num2 = value.BaseSuccess - (double)(num - 1) * value.Decay + (double)protectors * JewelBonus + (double)bloodStains * JewelFloor;
		num2 *= EventMult;
		if (puActive)
		{
			num2 *= PuMult;
		}
		return Math.Clamp(num2, FloorMin, CeilMax);
	}

	public float[] OriginalOutcomeProbabilities(int catalyzerId, int curLevel, int jewel1, int jewel2, int jewel3, bool puActive)
	{
		float num = (float)SuccessChance(catalyzerId, curLevel, jewel1, jewel2, jewel3, puActive);
		double num2 = 1.0 - (double)num;
		return new float[6]
		{
			num,
			(float)(num2 * ((double)(4f + 0.2f * (float)jewel1) + 1.2 * (double)jewel2) / 15.0),
			(float)(num2 * (double)(3f + 0.6f * (float)jewel2) * 0.06666667014360428),
			(float)(num2 * (double)(2f + 0.4f * (float)jewel2) * 0.06666667014360428),
			(float)(num2 * (double)(1f + 0.1f * (float)jewel2) * 0.06666667014360428),
			(float)(num2 * (double)(1f - 0.2f * (float)jewel1) * 0.06666667014360428)
		};
	}

	public double DowngradeFactor(int curLevel)
	{
		if (curLevel < 6)
		{
			if (curLevel < 3)
			{
				return 0.0;
			}
			return DowngradeLo;
		}
		return DowngradeHi;
	}
}
