using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using RakionServer.World.Database;

namespace RakionServer.World.Domain;

public static class BoxPrizeResolver
{
	private const byte ClassicClassCount = 5;

	public static readonly int[] WorkingExItems = new int[26]
	{
		10076, 10078, 10197, 10198, 10199, 10200, 10201, 10119, 10224, 10256,
		10183, 10188, 10105, 10103, 10104, 10118, 10125, 10147, 10148, 10193,
		10260, 10085, 10086, 10208, 10209, 10210
	};

	private static readonly Regex GemGrade = new Regex("\\b([SABCD])( Class)? Gem$", RegexOptions.CultureInvariant);

	public static List<int>? Resolve(BoxSpec spec, IReadOnlyDictionary<int, ItemDef> catalog, byte characterClass, Func<double> unit)
	{
		List<int> list = new List<int>();
		foreach (BoxPrize item in spec.Fixed)
		{
			if (!Add(list, item, catalog, characterClass, unit))
			{
				return null;
			}
		}
		if (spec.OneOf.Count > 0 && !Add(list, Weighted(spec.OneOf, unit), catalog, characterClass, unit))
		{
			return null;
		}
		return list;
	}

	private static bool Add(List<int> prizes, BoxPrize prize, IReadOnlyDictionary<int, ItemDef> catalog, byte characterClass, Func<double> unit)
	{
		for (int i = 0; i < prize.Count; i++)
		{
			List<int> list;
			switch (prize.Source)
			{
			case PrizeSource.Item:
			{
				object obj2;
				if (!catalog.ContainsKey(prize.ItemId))
				{
					obj2 = null;
				}
				else
				{
					int num2 = 1;
					obj2 = new List<int>(num2);
					CollectionsMarshal.SetCount((List<int>)obj2, num2);
					Span<int> span = CollectionsMarshal.AsSpan((List<int>?)obj2);
					int index = 0;
					span[index] = prize.ItemId;
				}
				list = (List<int>)obj2;
				break;
			}
			case PrizeSource.OwnClassSet:
				list = ClassSet(catalog, prize.Name, characterClass);
				break;
			case PrizeSource.AnyClassSet:
				list = ClassSet(catalog, prize.Name, (byte)Math.Min(4, (int)(unit() * 5.0)));
				break;
			case PrizeSource.Piece:
			{
				int? num = PickFrom(PieceItems(catalog, prize.PieceType, prize.Shop, characterClass), unit);
				object obj3;
				if (num.HasValue)
				{
					int valueOrDefault2 = num.GetValueOrDefault();
					int index = 1;
					obj3 = new List<int>(index);
					CollectionsMarshal.SetCount((List<int>)obj3, index);
					Span<int> span = CollectionsMarshal.AsSpan((List<int>?)obj3);
					int num2 = 0;
					span[num2] = valueOrDefault2;
				}
				else
				{
					obj3 = null;
				}
				list = (List<int>)obj3;
				break;
			}
			default:
			{
				int? num = PickFrom(PoolItems(catalog, prize.Pool, characterClass), unit);
				object obj;
				if (num.HasValue)
				{
					int valueOrDefault = num.GetValueOrDefault();
					int num2 = 1;
					obj = new List<int>(num2);
					CollectionsMarshal.SetCount((List<int>)obj, num2);
					Span<int> span = CollectionsMarshal.AsSpan((List<int>?)obj);
					int index = 0;
					span[index] = valueOrDefault;
				}
				else
				{
					obj = null;
				}
				list = (List<int>)obj;
				break;
			}
			}
			List<int> list2 = list;
			if (list2 == null)
			{
				return false;
			}
			prizes.AddRange(list2);
		}
		return true;
	}

	public static List<int>? ClassSet(IReadOnlyDictionary<int, ItemDef> catalog, string name, byte characterClass)
	{
		int bit = 1 << (int)characterClass;
		string capsule = Normalize(name + " Set");
		ItemDef itemDef = (from d in catalog.Values
			where d.Type == 10 && (d.Class & bit) != 0 && Normalize(d.Name) == capsule
			orderby d.Id
			select d).FirstOrDefault();
		if (itemDef != null)
		{
			int num = 1;
			List<int> list = new List<int>(num);
			CollectionsMarshal.SetCount(list, num);
			Span<int> span = CollectionsMarshal.AsSpan(list);
			int index = 0;
			span[index] = itemDef.Id;
			return list;
		}
		string prefix = Normalize(name);
		List<int> list2 = (from d in catalog.Values
			where d.Type <= 5 && (d.Class & bit) != 0 && !d.Name.Contains('(') && Normalize(d.Name).StartsWith(prefix, StringComparison.Ordinal)
			group d by d.Type into g
			select g.Min((ItemDef d) => d.Id) into id
			orderby id
			select id).ToList();
		if (list2.Count != 0)
		{
			return list2;
		}
		return null;
	}

	public static List<int> PoolItems(IReadOnlyDictionary<int, ItemDef> catalog, PrizePool pool, byte characterClass)
	{
		int bit = 1 << (int)characterClass;
		IEnumerable<ItemDef> values = catalog.Values;
		return (from d in pool switch
			{
				PrizePool.ShopEquipment => values.Where((ItemDef d) => d.Shop != 0 && (d.Type <= 8 || d.Type == 10) && (d.Class & bit) != 0 && !d.Name.Contains("Cafe")), 
				PrizePool.Creature => values.Where((ItemDef d) => d.Type == 8 && d.Shop != 0 && !IsKing(d)), 
				PrizePool.UniqueCreature => values.Where((ItemDef d) => d.Type == 8 && d.Shop == 0 && d.MaxEnchant != 0), 
				PrizePool.KingCreature => values.Where((ItemDef d) => d.Type == 8 && IsKing(d)), 
				PrizePool.Accessory => values.Where(delegate(ItemDef d)
				{
					byte type2 = d.Type;
					bool flag5 = (uint)(type2 - 6) <= 1u;
					return flag5 && d.Shop != 0 && (d.Class & bit) != 0;
				}), 
				PrizePool.Dye => values.Where((ItemDef d) => d.Type == 23), 
				PrizePool.ExItem => values.Where((ItemDef d) => WorkingExItems.Contains(d.Id)), 
				PrizePool.LuckyMix => values.Where(delegate(ItemDef d)
				{
					bool flag = d.Shop != 0;
					if (flag)
					{
						byte type = d.Type;
						bool flag2 = (((uint)(type - 12) <= 2u || type == 23) ? true : false);
						flag = flag2;
					}
					bool flag3 = flag || WorkingExItems.Contains(d.Id);
					if (!flag3)
					{
						bool flag2 = d.Type == 16;
						if (flag2)
						{
							bool flag4;
							switch (Grade(d))
							{
							case 'C':
							case 'D':
								flag4 = true;
								break;
							default:
								flag4 = false;
								break;
							}
							flag2 = flag4;
						}
						flag3 = flag2;
					}
					return flag3;
				}), 
				_ => Gems(values, pool), 
			}
			select d.Id into id
			orderby id
			select id).ToList();
	}

	public static List<int> PieceItems(IReadOnlyDictionary<int, ItemDef> catalog, byte type, byte shop, byte characterClass)
	{
		int bit = 1 << (int)characterClass;
		List<ItemDef> source = catalog.Values.Where((ItemDef d) => d.Type == type && (d.Class & bit) != 0 && d.Id / 1000 != 10 && !d.Name.Contains("Cafe") && d.Name.Length > 0 && d.Name.All((char c) => c < '\u0080')).ToList();
		List<int> list = (from d in source
			where d.Shop == shop
			select d.Id into id
			orderby id
			select id).ToList();
		if (list.Count <= 0)
		{
			return (from d in source
				select d.Id into id
				orderby id
				select id).ToList();
		}
		return list;
	}

	private static IEnumerable<ItemDef> Gems(IEnumerable<ItemDef> all, PrizePool pool)
	{
		IEnumerable<ItemDef> source = all.Where((ItemDef d) => d.Type == 16 && Grade(d).HasValue);
		return pool switch
		{
			PrizePool.CircleGem => GradeWeighted(source.Where(delegate(ItemDef d)
			{
				int num3 = d.Id / 100 % 10;
				return (uint)(num3 - 1) <= 1u;
			})), 
			PrizePool.SquareGem => GradeWeighted(source.Where(delegate(ItemDef d)
			{
				int num2 = d.Id / 100 % 10;
				return (uint)(num2 - 3) <= 1u;
			})), 
			PrizePool.HexagonGem => GradeWeighted(source.Where(delegate(ItemDef d)
			{
				int num = d.Id / 100 % 10;
				return (uint)(num - 5) <= 1u;
			})), 
			PrizePool.SClassGem => source.Where((ItemDef d) => Grade(d) == 'S'), 
			_ => source.Where(delegate(ItemDef d)
			{
				switch (Grade(d))
				{
				case 'A':
				case 'B':
				case 'S':
					return true;
				default:
					return false;
				}
			}), 
		};
	}

	private static IEnumerable<ItemDef> GradeWeighted(IEnumerable<ItemDef> gems)
	{
		return gems.SelectMany((ItemDef d) => Enumerable.Repeat(d, Grade(d) switch
		{
			'D' => 8, 
			'C' => 6, 
			'B' => 4, 
			'A' => 2, 
			_ => 1, 
		}));
	}

	public static char? Grade(ItemDef gem)
	{
		Match match = GemGrade.Match(gem.Name.TrimEnd());
		if (!match.Success)
		{
			return null;
		}
		return match.Groups[1].Value[0];
	}

	private static bool IsKing(ItemDef creature)
	{
		return creature.Name.TrimEnd().EndsWith("King", StringComparison.Ordinal);
	}

	private static int? PickFrom(List<int> items, Func<double> unit)
	{
		if (items.Count != 0)
		{
			return items[Math.Min(items.Count - 1, (int)(unit() * (double)items.Count))];
		}
		return null;
	}

	private static BoxPrize Weighted(IReadOnlyList<BoxPrize> choices, Func<double> unit)
	{
		double num = unit() * (double)choices.Sum((BoxPrize c) => c.Weight);
		foreach (BoxPrize choice in choices)
		{
			num -= (double)choice.Weight;
			if (num < 0.0)
			{
				return choice;
			}
		}
		return choices[choices.Count - 1];
	}

	private static string Normalize(string name)
	{
		return new string(name.Where(char.IsLetterOrDigit).Select(char.ToLowerInvariant).ToArray());
	}
}
