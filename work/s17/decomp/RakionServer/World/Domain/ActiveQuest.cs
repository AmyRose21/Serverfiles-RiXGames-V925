namespace RakionServer.World.Domain;

public readonly record struct ActiveQuest(int QuestId, int Progress, int Goal, long ExpiryMarker)
{
	public bool IsAccomplished => Progress >= Goal;

	public bool IsExpired(long nowMarker)
	{
		return nowMarker >= ExpiryMarker;
	}
}
