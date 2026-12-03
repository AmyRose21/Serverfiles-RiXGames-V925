using System;

namespace RakionServer.World.Domain;

public static class LotteryRules
{
	public const int GoldCost = 1000;

	public const int CashCost = 100;

	public const int NumbersPerTicket = 5;

	public const int PageSize = 10;

	public static bool IsPaymentType(byte paymentType)
	{
		if ((uint)paymentType <= 1u)
		{
			return true;
		}
		return false;
	}

	public static int Cost(byte paymentType)
	{
		return paymentType switch
		{
			0 => 1000, 
			1 => 100, 
			_ => throw new ArgumentOutOfRangeException("paymentType"), 
		};
	}

	public static bool HasRepeatedNumber(ReadOnlySpan<byte> numbers)
	{
		if (numbers.Length != 5)
		{
			return true;
		}
		for (int i = 0; i < numbers.Length - 1; i++)
		{
			for (int j = i + 1; j < numbers.Length; j++)
			{
				if (numbers[i] == numbers[j])
				{
					return true;
				}
			}
		}
		return false;
	}
}
