using System;

namespace RakionServer.World.Domain;

public static class BotHumanDamagePolicy
{
	private const int MinimumDamage = 10;

	private const int MaximumDamage = 80;

	public static int ResolveMelee(BotPlayer attacker)
	{
		BotDifficulty difficulty = attacker.Difficulty;
		return Math.Clamp(10 + attacker.Level + difficulty switch
		{
			BotDifficulty.Easy => 0, 
			BotDifficulty.Hard => 10, 
			_ => 5, 
		}, 10, 80);
	}
}
