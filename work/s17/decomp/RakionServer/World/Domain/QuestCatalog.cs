using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public sealed class QuestCatalog
{
	private readonly Dictionary<int, QuestDefinition> _byId;

	private readonly ILookup<int, QuestReward> _rewards;

	private readonly ILookup<int, QuestScrollEntry> _scrolls;

	public IReadOnlyList<QuestDefinition> Quests { get; }

	public IReadOnlyList<QuestReward> Rewards { get; }

	public IReadOnlyList<QuestScrollEntry> ScrollEntries { get; }

	public IReadOnlyList<TutorialQuestDefinition> TutorialQuests { get; }

	public IReadOnlyList<QuestReward> TutorialRewards { get; }

	public QuestCatalog(RepeatableQuestData repeatable, IReadOnlyList<TutorialQuestDefinition> tutorialQuests, IReadOnlyList<QuestReward> tutorialRewards)
	{
		ArgumentNullException.ThrowIfNull(repeatable, "repeatable");
		Quests = repeatable.Quests ?? throw new ArgumentNullException("repeatable");
		Rewards = repeatable.Rewards ?? throw new ArgumentNullException("repeatable");
		ScrollEntries = repeatable.ScrollEntries ?? throw new ArgumentNullException("repeatable");
		TutorialQuests = tutorialQuests ?? throw new ArgumentNullException("tutorialQuests");
		TutorialRewards = tutorialRewards ?? throw new ArgumentNullException("tutorialRewards");
		Validate();
		_byId = Quests.ToDictionary((QuestDefinition quest) => quest.Id);
		_rewards = Rewards.ToLookup((QuestReward reward) => reward.QuestId);
		_scrolls = ScrollEntries.ToLookup((QuestScrollEntry entry) => entry.ItemId);
	}

	public QuestDefinition? Find(int questId)
	{
		if (!_byId.TryGetValue(questId, out QuestDefinition value))
		{
			return null;
		}
		return value;
	}

	public IReadOnlyList<QuestReward> RewardsFor(int questId)
	{
		return _rewards[questId].ToList();
	}

	public IReadOnlyList<QuestScrollEntry> ScrollEntriesFor(int itemId)
	{
		return _scrolls[itemId].ToList();
	}

	public bool IsQuestScroll(int itemId)
	{
		return _scrolls.Contains(itemId);
	}

	private void Validate()
	{
		if (Quests.Count == 0 || TutorialQuests.Count == 0 || ScrollEntries.Count == 0)
		{
			throw new ArgumentException("El catálogo v925 de misiones está vacío.");
		}
		if (Quests.Any((QuestDefinition quest) => quest.Id < 0 || string.IsNullOrWhiteSpace(quest.Description) || quest.Type == 0 || quest.LimitTimeHours == 0 || quest.Constant <= 0) || (from quest in Quests
			group quest by quest.Id).Any((IGrouping<int, QuestDefinition> group) => group.Count() != 1))
		{
			throw new ArgumentException("Las misiones repetibles v925 no son válidas.");
		}
		if (Rewards.Any((QuestReward reward) => reward.ItemId <= 0 || !Quests.Any((QuestDefinition quest) => quest.Id == reward.QuestId)) || ScrollEntries.Any((QuestScrollEntry entry) => entry.Rate <= 0 || !Quests.Any((QuestDefinition quest) => quest.Id == entry.QuestId)))
		{
			throw new ArgumentException("Los premios o pergaminos v925 citan misiones inexistentes.");
		}
		if (TutorialQuests.Any((TutorialQuestDefinition quest) => quest.Id < 0 || string.IsNullOrWhiteSpace(quest.Description)) || (from quest in TutorialQuests
			group quest by quest.Id).Any((IGrouping<int, TutorialQuestDefinition> group) => group.Count() != 1))
		{
			throw new ArgumentException("Las misiones tutoriales v925 no son válidas.");
		}
		if (TutorialRewards.Any((QuestReward reward) => reward.ItemId <= 0 || !TutorialQuests.Any((TutorialQuestDefinition quest) => quest.Id == reward.QuestId)))
		{
			throw new ArgumentException("Las recompensas tutoriales v925 no son válidas.");
		}
	}
}
