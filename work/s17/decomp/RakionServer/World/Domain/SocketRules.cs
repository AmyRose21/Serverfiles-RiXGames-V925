using System;

namespace RakionServer.World.Domain;

public static class SocketRules
{
	public const int SocketHammer = 15000;

	public const int GemRemover = 15001;

	public const int SocketCount = 6;

	public const ushort NoSocket = 0;

	public const ushort EmptySocket = 1;

	public const byte Success = 0;

	public const byte Failed = 2;

	public static bool IsGem(int itemId)
	{
		bool flag;
		switch (GemFamily(itemId))
		{
		case 1:
		case 3:
		case 5:
			flag = true;
			break;
		default:
			flag = false;
			break;
		}
		if (flag)
		{
			int num = itemId % 100;
			if (num >= 1)
			{
				return num <= 35;
			}
			return false;
		}
		return false;
	}

	private static int GemFamily(int itemId)
	{
		if (itemId <= 15000 || itemId >= 15600)
		{
			return 0;
		}
		return itemId % 15000 / 100;
	}

	public static bool FitsSocket(int gemId, int index)
	{
		if (IsGem(gemId))
		{
			return GemFamily(gemId) == 1 + index / 2 * 2;
		}
		return false;
	}

	public static int Rank(int gemId)
	{
		return (gemId % 100 - 1) % 5;
	}

	public static double GemChance(int gemId)
	{
		return Rank(gemId) switch
		{
			0 => 1.0, 
			1 => 0.97, 
			2 => 0.94, 
			3 => 0.9, 
			_ => 0.65, 
		};
	}

	public static SocketDecision? Decide(int toolId, ReadOnlySpan<ushort> sockets, int index, double roll)
	{
		bool flag = ((index < 0 || index >= 6) ? true : false);
		if (flag || sockets.Length != 6)
		{
			return null;
		}
		ushort num = sockets[index];
		switch (toolId)
		{
		case 15000:
			if (num != 0)
			{
				return null;
			}
			return new SocketDecision(0, 1, num);
		case 15001:
			if (num <= 1)
			{
				return null;
			}
			return new SocketDecision(0, 0, num);
		default:
			if (num != 1 || !FitsSocket(toolId, index))
			{
				return null;
			}
			return checked((roll < GemChance(toolId)) ? new SocketDecision(0, (ushort)toolId, num) : new SocketDecision(2, (ushort)toolId, num));
		}
	}
}
