namespace RakionServer.World.Domain;

public static class ShopDurationRules
{
	public static bool ExpiresInBox(byte type)
	{
		bool flag = ((type == 9 || (uint)(type - 12) <= 1u) ? true : false);
		return !flag;
	}

	public static (int LimitTime, int PeriodStart) Expiry(byte type, int days, long nowMarker)
	{
		checked
		{
			if (days > 0 && ExpiresInBox(type))
			{
				return (LimitTime: (int)(nowMarker + unchecked((long)days) * 1440L), PeriodStart: (int)nowMarker);
			}
			return (LimitTime: 0, PeriodStart: 0);
		}
	}
}
