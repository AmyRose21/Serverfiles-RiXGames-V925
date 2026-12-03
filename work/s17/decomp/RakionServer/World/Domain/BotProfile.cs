namespace RakionServer.World.Domain;

public readonly record struct BotProfile(int AttackCooldownMs)
{
	public static BotProfile Normal => For(BotDifficulty.Normal);

	public static BotProfile For(BotDifficulty difficulty)
	{
		return difficulty switch
		{
			BotDifficulty.Easy => new BotProfile(2200), 
			BotDifficulty.Hard => new BotProfile(1300), 
			_ => new BotProfile(1700), 
		};
	}
}
