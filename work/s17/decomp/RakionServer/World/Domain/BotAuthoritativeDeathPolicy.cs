namespace RakionServer.World.Domain;

public static class BotAuthoritativeDeathPolicy
{
	public static bool IsClientEcho(Field field, PlayerRec victim, byte reportedKiller)
	{
		bool flag = !victim.Dead || field.State != 2;
		if (!flag)
		{
			MatchPhase phase = field.Phase;
			bool flag2 = phase - 1 <= MatchPhase.Playing;
			flag = !flag2;
		}
		if (flag)
		{
			return false;
		}
		byte lastDamageSourceSeat = victim.Vitals.LastDamageSourceSeat;
		if (lastDamageSourceSeat < 20)
		{
			return field.RecAt(lastDamageSourceSeat)?.Bot != null;
		}
		return false;
	}
}
