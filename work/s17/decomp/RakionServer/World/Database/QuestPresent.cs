namespace RakionServer.World.Database;

public sealed record QuestPresent(int ItemId, byte Level, long LimitMarker, long PeriodStart, bool Repost, string Note);
