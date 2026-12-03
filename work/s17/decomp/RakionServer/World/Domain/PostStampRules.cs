namespace RakionServer.World.Domain;

public static class PostStampRules
{
	public const int GoldStamp = 10026;

	public const int CashStamp = 10027;

	public const int PremiumStamp = 10238;

	public const byte MinimumLevel = 10;

	public const ushort DailyLimit = 3;

	public const int MaxNoteLength = 100;

	public const byte NotPostable = 0;

	public const byte GoldItem = 1;

	public const byte CashItem = 2;

	public static bool IsStamp(int itemId)
	{
		if ((uint)(itemId - 10026) <= 1u || itemId == 10238)
		{
			return true;
		}
		return false;
	}

	public static PostStampStatus Evaluate(PostStampCheck check)
	{
		if (!IsStamp(check.StampId))
		{
			return PostStampStatus.Failed;
		}
		if (check.SenderLevel < 10)
		{
			return PostStampStatus.LevelTooLow;
		}
		if (check.ItemPostType == 0 || check.ItemPosted)
		{
			return PostStampStatus.ItemNotPostable;
		}
		bool flag = check.StampId == 10026;
		if ((flag && check.ItemPostType != 1) || (!flag && check.ItemPostType != 2))
		{
			return PostStampStatus.WrongStamp;
		}
		if (!check.RecipientFound)
		{
			return PostStampStatus.NoSuchUser;
		}
		if (check.UsedToday >= 3)
		{
			return PostStampStatus.DailyLimit;
		}
		return PostStampStatus.Sent;
	}
}
