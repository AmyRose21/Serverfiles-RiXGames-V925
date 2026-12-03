using System;

namespace RakionServer.World.Domain;

public static class LoginRewardRules
{
	public const int MaxReady = 10;

	public const int OneDayBonusPack = 10193;

	private static readonly int[] BarMinutes = new int[10] { 10, 15, 20, 25, 30, 40, 50, 60, 75, 90 };

	public static int MinutesForNextBar(int ready)
	{
		return BarMinutes[Math.Clamp(ready, 0, 9)];
	}

	public static byte Tier(int ready)
	{
		return (byte)((ready < 3) ? 1u : ((ready < 7) ? 2u : 3u));
	}

	public static LoginGauge Tick(LoginGauge gauge)
	{
		if (gauge.Ready >= 10)
		{
			return gauge with
			{
				Minutes = 0
			};
		}
		int num = gauge.Minutes + 1;
		if (num < MinutesForNextBar(gauge.Ready))
		{
			return gauge with
			{
				Minutes = num
			};
		}
		return new LoginGauge(0, gauge.Ready + 1);
	}

	public static LoginPrize Prize(byte tier, int roll)
	{
		return tier switch
		{
			1 => (roll < 60) ? new LoginPrize(LoginPrizeKind.Gold, 3000) : new LoginPrize(LoginPrizeKind.EventPoints, 2), 
			2 => (roll < 55) ? new LoginPrize(LoginPrizeKind.Gold, 8000) : new LoginPrize(LoginPrizeKind.EventPoints, 5), 
			_ => (roll < 40) ? new LoginPrize(LoginPrizeKind.Gold, 20000) : ((roll < 80) ? new LoginPrize(LoginPrizeKind.EventPoints, 10) : new LoginPrize(LoginPrizeKind.Item, 1, 10193)), 
		};
	}
}
