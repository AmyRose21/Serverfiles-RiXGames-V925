using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public static class AchievementRules
{
	public const int RecentCount = 5;

	public static readonly IReadOnlyDictionary<int, (int[] Main, int[] Sub)> Checklists = new Dictionary<int, (int[], int[])>
	{
		[1] = (Array.Empty<int>(), new int[4] { 1, 2, 3, 4 }),
		[3] = (new int[6] { 130, 131, 132, 133, 134, 135 }, Array.Empty<int>()),
		[8] = (Array.Empty<int>(), new int[3] { 15, 16, 17 }),
		[9] = (Array.Empty<int>(), new int[4] { 18, 19, 20, 21 })
	};

	public const int TypeSameCharacterStat = 2;

	public const int TypeItemGrade = 4;

	public const int TypeGift = 6;

	public const int TypeChampion = 7;

	public const int TypePowerItem = 12;

	public const int TypeAllClasses = 13;

	public const int TypeCharacterDeleted = 14;

	public const int TypeLoginReward = 15;

	public const int TypeDyedOutfit = 16;

	public const int TypeCashOutfit = 17;

	public const int TypeClanCreated = 18;

	public const int TypeEventPoints = 19;

	public const int TypeBags = 20;

	public const int TypeCreatures = 21;

	public const int TypeCostumePurchase = 22;

	public const int TypeGearPurchase = 23;

	public const int TypeGearSale = 24;

	public const int TypeCreatureLevel = 25;

	public const int TypeRename = 26;

	public const int TypeClanWarKills = 27;

	public const int TypeClassSlayer = 28;

	public const int TypeAdvancedClassSlayer = 33;

	public const int TypeTotalKills = 38;

	public const int TypeNormalLevel = 39;

	public const int TypeAdvancedLevel = 40;

	public const int TypeGold = 41;

	public const int TypeStageRank = 44;

	public const int TypeWinQuests = 45;

	public const int TypeKillQuests = 46;

	public const int TypeQuests = 47;

	public const int TypeDye = 48;

	public const int TypeEnchant = 49;

	public const int TypeDissolve = 50;

	public const int TypeThemeParkRank = 51;

	public const int TypeAchievementPoints = 52;

	public const int TypeDualistSlayer = 53;

	public static readonly IReadOnlySet<int> ThemeParkStages = new HashSet<int> { 71, 72 };

	public static readonly IReadOnlySet<int> PowerItems = new HashSet<int> { 10103, 10104, 10105 };

	public const byte ClassicClassCount = 5;

	public const byte DualistClass = 5;

	public const byte MaxLevel = 99;

	public static AchievementSnapshot Evaluate(AchievementCatalog catalog, IReadOnlyDictionary<AchievementCounterKey, long> counters, IReadOnlyCollection<AchievementCompletion> stored, ushort title, DateTime now)
	{
		Dictionary<int, DateTime> dictionary = stored.Where((AchievementCompletion c) => !c.Sub).ToDictionary((AchievementCompletion c) => c.Id, (AchievementCompletion c) => c.CompletedAt);
		Dictionary<int, DateTime> dictionary2 = stored.Where((AchievementCompletion c) => c.Sub).ToDictionary((AchievementCompletion c) => c.Id, (AchievementCompletion c) => c.CompletedAt);
		List<AchievementCompletion> list = new List<AchievementCompletion>();
		List<AchievementProgressEntry> list2 = new List<AchievementProgressEntry>(catalog.Sub.Count);
		foreach (SubAchievementDefinition item in catalog.Sub)
		{
			long valueOrDefault = counters.GetValueOrDefault(AchievementCounterKey.Of(item.Type, item.Terms1, item.Terms2));
			bool flag = dictionary2.ContainsKey(item.Id) || Reached(valueOrDefault, item.TargetCount);
			if (flag && !dictionary2.ContainsKey(item.Id))
			{
				dictionary2[item.Id] = now;
				list.Add(new AchievementCompletion(Sub: true, item.Id, now));
			}
			list2.Add(Entry(item.Id, valueOrDefault, item.TargetCount, flag));
		}
		Dictionary<int, AchievementProgressEntry> main = new Dictionary<int, AchievementProgressEntry>(catalog.Main.Count);
		bool flag2 = true;
		while (flag2)
		{
			flag2 = false;
			foreach (AchievementDefinition item2 in catalog.Main)
			{
				(int[], int[]) value;
				long value2 = (Checklists.TryGetValue(item2.Id, out value) ? ((value.Item1.All(dictionary.ContainsKey) && value.Item2.All(dictionary2.ContainsKey)) ? 1 : 0) : ((item2.Type != 52) ? counters.GetValueOrDefault(AchievementCounterKey.Of(item2.Type, item2.Terms1, item2.Terms2)) : PointsOf(catalog, dictionary)));
				bool flag3 = dictionary.ContainsKey(item2.Id) || Reached(value2, item2.TargetCount);
				if (flag3 && !dictionary.ContainsKey(item2.Id))
				{
					dictionary[item2.Id] = now;
					list.Add(new AchievementCompletion(Sub: false, item2.Id, now));
					flag2 = true;
				}
				main[item2.Id] = Entry(item2.Id, value2, item2.TargetCount, flag3);
			}
		}
		uint points = (uint)PointsOf(catalog, dictionary);
		ushort[] recent = (from p in (from p in dictionary
				orderby p.Value descending, p.Key descending
				select p).Take(5)
			select (ushort)p.Key).ToArray();
		ushort title2 = (ushort)((title != 0 && dictionary.ContainsKey(title)) ? title : 0);
		return new AchievementSnapshot(catalog.Main.Select((AchievementDefinition d) => main[d.Id]).ToList(), list2, list, recent, title2, points);
	}

	private static long PointsOf(AchievementCatalog catalog, IReadOnlyDictionary<int, DateTime> doneMain)
	{
		IReadOnlyDictionary<int, DateTime> doneMain2 = doneMain;
		return catalog.Main.Where((AchievementDefinition d) => doneMain2.ContainsKey(d.Id)).Sum((Func<AchievementDefinition, long>)((AchievementDefinition d) => Math.Max(0, d.Points)));
	}

	public static IReadOnlyList<AchievementCounterKey> PurchaseCounters(byte itemType, int itemId)
	{
		List<AchievementCounterKey> list = new List<AchievementCounterKey>(2);
		if (IsGear(itemType))
		{
			list.Add(AchievementCounterKey.Of(23));
		}
		else if (itemType >= 19 && itemType <= 21)
		{
			list.Add(AchievementCounterKey.Of(22));
		}
		if (PowerItems.Contains(itemId))
		{
			list.Add(AchievementCounterKey.Of(12, itemId.ToString()));
		}
		return list;
	}

	public static IReadOnlyList<AchievementCounterKey> SaleCounters(byte itemType)
	{
		if (!IsGear(itemType))
		{
			return Array.Empty<AchievementCounterKey>();
		}
		return new AchievementCounterKey[1] { AchievementCounterKey.Of(24) };
	}

	public static IReadOnlyList<AchievementCounterKey> QuestCounters(byte questType)
	{
		List<AchievementCounterKey> list = new List<AchievementCounterKey>(2) { AchievementCounterKey.Of(47) };
		switch (questType)
		{
		case 1:
			list.Add(AchievementCounterKey.Of(46));
			break;
		case 2:
		case 3:
		case 4:
			list.Add(AchievementCounterKey.Of(45));
			break;
		}
		return list;
	}

	public static IReadOnlyList<AchievementCounterKey> StageRankCounter(int stageId, byte rank)
	{
		if (!ThemeParkStages.Contains(stageId))
		{
			return Array.Empty<AchievementCounterKey>();
		}
		return new AchievementCounterKey[1] { AchievementCounterKey.Of(51, stageId.ToString(), rank.ToString()) };
	}

	public static AchievementCounterKey GiftCounter(int stampId)
	{
		return AchievementCounterKey.Of(6, stampId.ToString());
	}

	private static bool IsGear(byte itemType)
	{
		return itemType <= 5;
	}

	public static IReadOnlyList<AchievementCounterKey> KillCounters(byte victimClass, byte victimAdvance, bool clanWarOpponent = false)
	{
		List<AchievementCounterKey> list = new List<AchievementCounterKey>(4) { AchievementCounterKey.Of(38) };
		if (clanWarOpponent)
		{
			list.Add(AchievementCounterKey.Of(27));
		}
		if (victimClass < 5)
		{
			list.Add(AchievementCounterKey.Of(28 + victimClass));
			if (victimAdvance != 0)
			{
				list.Add(AchievementCounterKey.Of(33 + victimClass));
			}
		}
		else if (victimClass == 5)
		{
			list.Add(AchievementCounterKey.Of(53));
		}
		return list;
	}

	public static IReadOnlyList<(AchievementCounterKey Key, long Value)> StateCounters(IReadOnlyList<AchievementCharacterState> characters, long gold, int statTarget = 77)
	{
		return StateCounters(characters, new AchievementAccountState(gold, 0L), statTarget);
	}

	public static IReadOnlyList<(AchievementCounterKey Key, long Value)> StateCounters(IReadOnlyList<AchievementCharacterState> characters, AchievementAccountState account, int statTarget = 77)
	{
		long gold = account.Gold;
		List<(AchievementCounterKey, long)> result = new List<(AchievementCounterKey, long)>();
		Add(AchievementCounterKey.Of(13), (from c in characters
			where c.Class <= 5
			select c.Class).Distinct().Count());
		Add(AchievementCounterKey.Of(39), characters.Select((AchievementCharacterState c) => (byte)((c.Advance == 0) ? c.Level : 99)).DefaultIfEmpty<byte>(0).Max());
		Add(AchievementCounterKey.Of(40), (from c in characters
			where c.Advance != 0
			select c.Level).DefaultIfEmpty<byte>(0).Max());
		Add(AchievementCounterKey.Of(41), gold);
		for (byte b = 1; b <= 5; b++)
		{
			byte minimum = b;
			Add(AchievementCounterKey.Of(44, b.ToString()), characters.Sum((AchievementCharacterState c) => c.StageRanks.Skip(1).Count((byte r) => r >= minimum)));
		}
		for (byte b2 = 2; b2 <= 5; b2++)
		{
			byte wanted = b2;
			Add(AchievementCounterKey.Of(4, b2.ToString()), characters.Sum((AchievementCharacterState c) => c.ItemGrades.Count((byte g) => g == wanted)));
		}
		AchievementCharacterState achievementCharacterState = (from c in characters
			where c.AttackStats.Count >= 4
			orderby c.AttackStats.Take(4).Sum((byte s) => Math.Min(s, statTarget)) descending
			select c).FirstOrDefault();
		if (achievementCharacterState != null)
		{
			for (int i = 0; i < 4; i++)
			{
				Add(AchievementCounterKey.Of(2, i.ToString()), achievementCharacterState.AttackStats[i]);
			}
		}
		Add(AchievementCounterKey.Of(7, ((byte)5).ToString()), characters.Select((AchievementCharacterState c) => c.StageRanks.Skip(1).Count((byte r) => r >= 5)).DefaultIfEmpty(0).Max());
		Add(AchievementCounterKey.Of(19), account.EventPoints);
		Add(AchievementCounterKey.Of(20), account.Bags);
		IReadOnlyList<int> readOnlyList = account.CreatureLevels ?? Array.Empty<int>();
		Add(AchievementCounterKey.Of(21), readOnlyList.Count);
		Add(AchievementCounterKey.Of(25), readOnlyList.DefaultIfEmpty(0).Max());
		Add(AchievementCounterKey.Of(17), characters.Any((AchievementCharacterState c) => FullOutfit(c.Equipment)?.All((AchievementEquip e) => e.Cash) ?? false) ? 1 : 0);
		Add(AchievementCounterKey.Of(16), characters.Any(delegate(AchievementCharacterState c)
		{
			IReadOnlyList<AchievementEquip> outfit = FullOutfit(c.Equipment);
			return outfit != null && outfit[0].DyeColor != 0 && outfit.All((AchievementEquip e) => e.DyeColor == outfit[0].DyeColor);
		}) ? 1 : 0);
		return result;
		void Add(AchievementCounterKey key, long value)
		{
			if (value > 0)
			{
				result.Add((key, value));
			}
		}
	}

	private static IReadOnlyList<AchievementEquip>? FullOutfit(IReadOnlyList<AchievementEquip>? equipment)
	{
		if (equipment == null)
		{
			return null;
		}
		List<AchievementEquip> list = equipment.Where((AchievementEquip e) => IsGear(e.Type)).ToList();
		int num = list.Aggregate(0, (int m, AchievementEquip e) => m | (1 << (int)e.Type));
		if ((num & 0xF) != 15 || (num & 0x30) == 0)
		{
			return null;
		}
		return list;
	}

	public static bool CanWearTitle(ushort title, IReadOnlyCollection<AchievementCompletion> stored)
	{
		if (title != 0)
		{
			return stored.Any((AchievementCompletion c) => !c.Sub && c.Id == title);
		}
		return true;
	}

	private static bool Reached(long value, int target)
	{
		if (target > 0)
		{
			return value >= target;
		}
		return false;
	}

	private static AchievementProgressEntry Entry(int id, long value, int target, bool done)
	{
		long num = Math.Clamp(value, 0L, Math.Max(0, target));
		if (done && target > 0)
		{
			num = target;
		}
		return new AchievementProgressEntry(checked((ushort)id), (uint)num, done);
	}
}
