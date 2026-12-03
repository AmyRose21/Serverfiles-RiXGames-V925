using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record RepeatableQuestData(IReadOnlyList<QuestDefinition> Quests, IReadOnlyList<QuestReward> Rewards, IReadOnlyList<QuestScrollEntry> ScrollEntries);
