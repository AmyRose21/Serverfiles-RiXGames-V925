using System;

namespace RakionServer.World.Domain;

public static class CoreCatalystRules
{
	public const int EventCore = 13006;

	public const int NakCore = 13007;

	public const int GolemCore = 13008;

	public const int DragonCore = 13009;

	public const int SuperCoreNormal = 13103;

	public const int SuperCoreAdvanced = 13104;

	public const int UltraCore = 13105;

	public const int SuperCoreLevel = 15;

	public const int UltraCoreLevel = 20;

	public static bool IsItemCore(int catalystId)
	{
		if (catalystId == 13006 || (uint)(catalystId - 13103) <= 2u)
		{
			return true;
		}
		return false;
	}

	public static bool IsCreatureCore(int catalystId)
	{
		if ((uint)(catalystId - 13007) <= 2u)
		{
			return true;
		}
		return false;
	}

	public static int? ItemLevel(int catalystId, int currentLevel, byte grade)
	{
		switch (catalystId)
		{
		case 13006:
			if (currentLevel < 20)
			{
				return currentLevel + 1;
			}
			break;
		case 13103:
			if (currentLevel < 15 && grade <= 1)
			{
				return 15;
			}
			break;
		case 13104:
			if (currentLevel < 15)
			{
				return 15;
			}
			break;
		case 13105:
			if (currentLevel < 20)
			{
				return currentLevel + 1;
			}
			break;
		}
		return null;
	}

	public static int? CreatureLevel(int catalystId, int currentLevel)
	{
		int num = catalystId switch
		{
			13007 => 1, 
			13008 => 5, 
			13009 => 10, 
			_ => 0, 
		};
		int num2 = Math.Max(currentLevel, 1);
		if (num == 0 || num2 >= 99)
		{
			return null;
		}
		return Math.Min(num2 + num, 99);
	}
}
