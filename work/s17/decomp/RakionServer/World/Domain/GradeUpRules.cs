using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class GradeUpRules
{
	public const byte MinGrade = 1;

	public const byte MaxGrade = 5;

	public const int RequiredEnchant = 15;

	public const int BlessTool = 10035;

	public const byte Success = 0;

	public const byte NeedsPlus15 = 1;

	public const byte MaxGradeReached = 2;

	public const byte Unavailable = 3;

	public const byte RollFailed = 5;

	private static readonly Dictionary<int, double> ToolChance = new Dictionary<int, double>
	{
		[10032] = 0.5,
		[10033] = 0.7,
		[10034] = 0.9,
		[10035] = 1.0
	};

	public const double BlessChance = 0.1;

	private static readonly int[] ValueStep = new int[10] { 2, 2, 2, 2, 2, 5, 5, 1, 1, 1 };

	public static bool IsTool(int itemId)
	{
		return ToolChance.ContainsKey(itemId);
	}

	public static GradeUpDecision Decide(int toolId, int enchantLevel, ItemGrade current, GradeUpRolls rolls)
	{
		byte[] addedOptions = Array.Empty<byte>();
		if (!ToolChance.TryGetValue(toolId, out var value))
		{
			return new GradeUpDecision(3, Upgraded: false, current, addedOptions);
		}
		if (enchantLevel < 15)
		{
			return new GradeUpDecision(1, Upgraded: false, current, addedOptions);
		}
		if (current.Grade >= 5)
		{
			return new GradeUpDecision(2, Upgraded: false, current, addedOptions);
		}
		if (rolls.Grade >= value)
		{
			return new GradeUpDecision(5, Upgraded: false, current, addedOptions);
		}
		byte grade = (byte)(Math.Max(current.Grade, (byte)1) + 1);
		byte[] options = (byte[])current.Options.Clone();
		byte[] addedOptions2 = AddOption(options, grade, rolls.OptionType, rolls.OptionValue);
		byte bless = ((toolId == 10035 && rolls.Bless < 0.1) ? NextBless(current.Bless) : current.Bless);
		return new GradeUpDecision(0, Upgraded: true, new ItemGrade(grade, bless, options), addedOptions2);
	}

	private static byte[] AddOption(byte[] options, byte grade, double typeRoll, double valueRoll)
	{
		for (int i = 0; i < 6; i++)
		{
			if (options[i * 2 + 1] == 0)
			{
				int num = Math.Clamp((int)(typeRoll * (double)ValueStep.Length), 0, ValueStep.Length - 1);
				int value = ValueStep[num] * (grade + (int)(Math.Clamp(valueRoll, 0.0, 0.999) * (double)(grade + 1)));
				options[i * 2] = (byte)num;
				options[i * 2 + 1] = (byte)Math.Clamp(value, 1, 40);
				return new byte[2]
				{
					options[i * 2],
					options[i * 2 + 1]
				};
			}
		}
		return Array.Empty<byte>();
	}

	private static byte NextBless(byte bless)
	{
		for (int i = 0; i < 4; i++)
		{
			if ((bless & (1 << i)) == 0)
			{
				return (byte)(bless | (1 << i));
			}
		}
		return bless;
	}
}
