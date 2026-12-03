namespace RakionServer.World.Domain;

public static class GamePointRules
{
	public static GamePointLimit GetLimit(byte mode, byte round, byte maxRounds)
	{
		switch (mode)
		{
		case 0:
			return new GamePointLimit(1500u, 500u);
		case 1:
			if (round == maxRounds)
			{
				return new GamePointLimit(80u, 200u);
			}
			return new GamePointLimit(100u, 100u);
		case 2:
		case 4:
			return new GamePointLimit(115u, 160u);
		case 3:
			return new GamePointLimit(90u, 70u);
		case 9:
			return new GamePointLimit(300u, 300u);
		default:
			return default(GamePointLimit);
		}
	}

	public static bool IsValid(byte mode, byte round, byte maxRounds, uint exp, uint gold)
	{
		GamePointLimit limit = GetLimit(mode, round, maxRounds);
		if (exp <= limit.MaxExp)
		{
			return gold <= limit.MaxGold;
		}
		return false;
	}

	public static GamePointLimit ServerAward(byte mode, byte round, byte maxRounds, byte outcome)
	{
		GamePointLimit limit = GetLimit(mode, round, maxRounds);
		uint num = outcome switch
		{
			1 => 100u, 
			2 => 40u, 
			_ => 60u, 
		};
		return new GamePointLimit(limit.MaxExp * num / 100, limit.MaxGold * num / 100);
	}

	public static uint CellExp(uint baseExp, bool equipped)
	{
		if (!equipped)
		{
			return 0u;
		}
		return baseExp;
	}
}
