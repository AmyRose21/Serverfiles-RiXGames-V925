using System;

namespace RakionServer.World.Domain;

public static class RandomMaterialRules
{
	public const int ItemBag = 10248;

	public const int CreatureBag = 10249;

	public const int MinAmount = 1;

	public const int MaxAmount = 5;

	public const double PieceChance = 0.05;

	private const int KindsPerBag = 4;

	private const int CreatureFirst = 4;

	private const int PieceIndex = 8;

	public static bool IsBag(int itemId)
	{
		if ((uint)(itemId - 10248) <= 1u)
		{
			return true;
		}
		return false;
	}

	public static DecomposeReward? Open(int itemId, double kindRoll, double amountRoll, double pieceRoll)
	{
		if (!IsBag(itemId))
		{
			return null;
		}
		int[] array = new int[DecomposeRules.Materials.Length];
		int num = ((itemId == 10249) ? 4 : 0) + Pick(kindRoll, 4);
		array[num] = 1 + Pick(amountRoll, 5);
		if (pieceRoll < 0.05)
		{
			array[8] = 1;
		}
		return new DecomposeReward(array, 1);
	}

	private static int Pick(double roll, int count)
	{
		return Math.Clamp((int)(roll * (double)count), 0, count - 1);
	}
}
