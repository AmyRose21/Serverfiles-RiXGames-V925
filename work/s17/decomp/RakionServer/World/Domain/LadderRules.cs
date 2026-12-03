using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public static class LadderRules
{
	public const byte MaxLevel = 20;

	public const byte RankSymbolCount = 20;

	public const int MinTotalPlayers = 2;

	public const int MaxTotalPlayers = 16;

	public const int WinPoints = 20;

	public const int DrawPoints = 5;

	public const int LosePoints = 10;

	public const int DisconnectPoints = 10;

	public const int StreakBonusStep = 2;

	public const int StreakBonusMax = 10;

	public static int WinBonus { get; set; }

	public static uint MaxPoints => LevelEnd(20);

	public static byte[] SelectedMaps(ReadOnlySpan<byte> extra, IReadOnlyCollection<byte> allowed)
	{
		List<byte> list = new List<byte>();
		ReadOnlySpan<byte> readOnlySpan = extra;
		for (int i = 0; i < readOnlySpan.Length; i++)
		{
			byte b = readOnlySpan[i];
			if (b != 0 && !list.Contains(b))
			{
				list.Add(b);
			}
		}
		if (list.Count == 0)
		{
			return allowed.ToArray();
		}
		return list.Where(((IEnumerable<byte>)allowed).Contains<byte>).ToArray();
	}

	public static bool IsValidTotal(int total)
	{
		if (total >= 2 && total <= 16)
		{
			return total % 2 == 0;
		}
		return false;
	}

	public static bool CanSearch(int activeCharId, int fieldId, byte status)
	{
		if (activeCharId > 0 && fieldId < 0)
		{
			return status != 3;
		}
		return false;
	}

	public static uint LevelEnd(int level)
	{
		int num = Math.Clamp(level, 0, 20);
		return (uint)(50 * num * (num + 1));
	}

	public static byte LevelFor(uint points)
	{
		for (byte b = 1; b < 20; b++)
		{
			if (points < LevelEnd(b))
			{
				return b;
			}
		}
		return 20;
	}

	public static byte RankSymbol(byte level)
	{
		return (byte)Math.Clamp(level - 1, 0, 19);
	}

	public static int Delta(LadderOutcome outcome, short streakAfter)
	{
		return outcome switch
		{
			LadderOutcome.Win => 20 + WinBonus + Math.Min(Math.Max(streakAfter - 1, 0) * 2, 10), 
			LadderOutcome.Draw => 5, 
			LadderOutcome.Lose => -10, 
			_ => -10, 
		};
	}

	public static short NextStreak(short streak, LadderOutcome outcome)
	{
		return outcome switch
		{
			LadderOutcome.Win => (short)Math.Min(Math.Max((int)streak, 0) + 1, 32767), 
			LadderOutcome.Draw => 0, 
			_ => (short)Math.Max(Math.Min((int)streak, 0) - 1, -32768), 
		};
	}

	public static LadderRecord Apply(LadderRecord before, LadderOutcome outcome)
	{
		short num = NextStreak(before.Streak, outcome);
		long num2 = Math.Clamp(before.Points + Delta(outcome, num), 0L, MaxPoints);
		LadderRecord result = before with
		{
			Points = (uint)num2,
			Level = LevelFor((uint)num2),
			Wins = Add(before.Wins, outcome == LadderOutcome.Win)
		};
		ushort losses = before.Losses;
		bool increment = ((outcome == LadderOutcome.Lose || outcome == LadderOutcome.Disconnect) ? true : false);
		result.Losses = Add(losses, increment);
		result.Draws = Add(before.Draws, outcome == LadderOutcome.Draw);
		result.Disconnects = Add(before.Disconnects, outcome == LadderOutcome.Disconnect);
		result.Streak = num;
		return result;
	}

	public static LadderOutcome OutcomeFor(byte team, byte winner)
	{
		if (winner <= 1)
		{
			if (team != winner)
			{
				return LadderOutcome.Lose;
			}
			return LadderOutcome.Win;
		}
		return LadderOutcome.Draw;
	}

	private static ushort Add(ushort value, bool increment)
	{
		if (!increment || value >= ushort.MaxValue)
		{
			return value;
		}
		return (ushort)(value + 1);
	}
}
