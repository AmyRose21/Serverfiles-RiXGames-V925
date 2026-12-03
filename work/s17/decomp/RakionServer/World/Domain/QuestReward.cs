namespace RakionServer.World.Domain;

public sealed record QuestReward(int QuestId, int ItemId, byte Level, uint LimitTime, bool Repost, string PostMessage);
