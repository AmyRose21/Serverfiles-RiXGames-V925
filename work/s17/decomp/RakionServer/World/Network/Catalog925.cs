using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using RakionServer.World.Database;

namespace RakionServer.World.Network;

public static class Catalog925
{
	public readonly record struct Entry(int Id, byte Type, byte Class, byte Level, byte Shop, int Gold, int Cash, int Quantity, int[]? Members = null, bool Renewable = false, int PeriodMinutes = 0, int AutoPermanentDays = 0, byte PostType = 0, bool BulkPurchase = false, byte ComposeGroup = 0, bool Extractable = false, byte MaxEnchant = 0, bool Undissolvable = false, byte EnchantTarget = 0, string Name = "", int EventPointPrice = 0, byte GoldDays = 0, byte CashDays = 0, byte EventDays = 0, bool Dyeable = false, int ClanPointPrice = 0, byte ClanDays = 0);

	public readonly record struct ApplyResult(int Adapted, IReadOnlyList<ItemDef> Added);

	private const int RecordPrefix = 2;

	private const int FixedBlock = 114;

	private const int TrailingStrings = 5;

	private static byte Byte(byte[] data, int at)
	{
		if (at >= data.Length)
		{
			return 0;
		}
		return data[at];
	}

	private static int NulAt(byte[] data, int from)
	{
		int num = ((from < data.Length) ? Array.IndexOf(data, (byte)0, from) : (-1));
		if (num < 0)
		{
			throw new InvalidDataException("Registro v925 truncado en items.dat.");
		}
		return num;
	}

	public static int PackQuantity(string name, byte type)
	{
		if (type != 12)
		{
			return 1;
		}
		Match match = Regex.Match(name, "\\(([1-9][0-9]{0,2}) ?EA\\)$");
		if (!match.Success)
		{
			return 1;
		}
		return int.Parse(match.Groups[1].Value, CultureInfo.InvariantCulture);
	}

	public static Dictionary<int, Entry> Parse(string path)
	{
		byte[] array = File.ReadAllBytes(path);
		if (array.Length < 100000 || array.Length > 16000000)
		{
			throw new InvalidDataException("Catálogo v925 fuera de los límites.");
		}
		Dictionary<int, Entry> dictionary = new Dictionary<int, Entry>();
		List<(int, int, byte)> list = new List<(int, int, byte)>();
		int num = 2;
		while (num < array.Length)
		{
			int num2 = num;
			int num3 = num2 + 14;
			int num4 = NulAt(array, num3);
			int num5 = num4 + 1;
			int from = num5 + 4;
			int num6 = NulAt(array, from);
			int num7 = NulAt(array, num6 + 1);
			int num8 = num7 + 1 + 114;
			for (int i = 0; i < 5; i++)
			{
				num8 = NulAt(array, num8) + 1;
			}
			num = num8;
			int num9 = BinaryPrimitives.ReadUInt16LittleEndian(array.AsSpan(num2));
			if (num9 == 0 || num9 == 65535 || num3 == num4)
			{
				continue;
			}
			int num10 = num7 + 1;
			if (num10 + 40 > array.Length)
			{
				continue;
			}
			byte num11 = array[num10];
			byte b = array[num10 + 1];
			byte b2 = array[num10 + 2];
			byte b3 = array[num10 + 24];
			byte b4 = array[num10 + 36];
			int num12 = BinaryPrimitives.ReadInt32LittleEndian(array.AsSpan(num10 + 3));
			int num13 = BinaryPrimitives.ReadInt32LittleEndian(array.AsSpan(num10 + 7));
			if (num11 <= 2 && b <= 63 && b2 <= 99 && b3 <= 2 && b4 <= 30 && num12 >= 0 && num13 >= 0)
			{
				string @string = Encoding.Latin1.GetString(array, num3, num5 - 1 - num3);
				bool renewable = num10 + 46 <= array.Length && array[num10 + 45] == 1;
				int periodMinutes = ((num10 + 60 <= array.Length) ? Math.Max(0, BinaryPrimitives.ReadInt32LittleEndian(array.AsSpan(num10 + 56))) : 0);
				int autoPermanentDays = ((num10 + 48 <= array.Length) ? array[num10 + 47] : 0);
				byte postType = array[num10 + 32];
				bool bulkPurchase = array[num10 + 28] == 1;
				Entry value = new Entry(num9, b4, b, b2, b3, (b3 == 1) ? num12 : 0, (b3 == 2) ? num13 : 0, PackQuantity(@string, b4), null, renewable, periodMinutes, autoPermanentDays, postType, bulkPurchase, array[num10 + 38], array[num10 + 33] == 1, array[num10 + 30], array[num10 + 27] == 1, array[num10 + 37], @string, (array[num10 + 25] != 0) ? Math.Max(0, BinaryPrimitives.ReadInt32LittleEndian(array.AsSpan(num10 + 11))) : 0, Byte(array, num10 + 41), Byte(array, num10 + 42), Byte(array, num10 + 43), array[num10 + 35] != 0, (array[num10 + 26] != 0) ? Math.Max(0, BinaryPrimitives.ReadInt32LittleEndian(array.AsSpan(num10 + 15))) : 0, Byte(array, num10 + 44));
				if (!dictionary.TryAdd(num9, value))
				{
					throw new InvalidDataException("El catálogo v925 contiene IDs ambiguos.");
				}
				if (value.Type == 10)
				{
					list.Add((num9, num3, value.Class));
				}
			}
		}
		foreach (var item in list)
		{
			int[] array2 = FindSetMembers(array, item.Item2, dictionary, item.Item1, item.Item3);
			if (array2.Length == 6 && dictionary.TryGetValue(item.Item1, out var value2))
			{
				dictionary[item.Item1] = value2 with
				{
					Members = array2
				};
			}
		}
		if (dictionary.Count < 4000 || !dictionary.TryGetValue(8000, out var value3) || value3.Shop != 1 || value3.Gold != 1000 || !dictionary.TryGetValue(12000, out var value4) || value4.Shop != 1 || value4.Gold != 800)
		{
			throw new InvalidDataException("El archivo no coincide con el catálogo v925 esperado.");
		}
		return dictionary;
	}

	public static int[] FindSetMembers(byte[] data, int nameStart, Dictionary<int, Entry> parsed, int setId, byte setClass)
	{
		int num = Math.Max(0, nameStart + 64);
		int num2 = Math.Min(data.Length - 12, nameStart + 144);
		for (int i = num; i <= num2; i++)
		{
			int[] array = new int[6];
			int num3 = 0;
			bool flag = true;
			for (int j = 0; j < 6 && flag; j++)
			{
				int num4 = BinaryPrimitives.ReadUInt16LittleEndian(data.AsSpan(i + j * 2));
				if (num4 == 0 || num4 == setId || !parsed.TryGetValue(num4, out var value) || value.Type > 5 || (value.Class != 0 && setClass != 63 && (value.Class & setClass) == 0))
				{
					flag = false;
					break;
				}
				for (int k = 0; k < j; k++)
				{
					if (array[k] == num4)
					{
						flag = false;
					}
				}
				array[j] = num4;
				num3 |= 1 << (int)value.Type;
			}
			if (flag && (num3 & 0xF) == 15 && ((uint)num3 & 0x30u) != 0)
			{
				return array;
			}
		}
		return Array.Empty<int>();
	}

	public static ApplyResult Apply(Dictionary<int, ItemDef> definitions, string path)
	{
		return ApplyEntries(definitions, Parse(path).Values);
	}

	public static ApplyResult ApplyEntries(Dictionary<int, ItemDef> definitions, IEnumerable<Entry> entries)
	{
		List<ItemDef> list = new List<ItemDef>();
		int num = 0;
		foreach (Entry entry in entries)
		{
			if (!definitions.TryGetValue(entry.Id, out ItemDef value))
			{
				value = new ItemDef
				{
					Id = entry.Id,
					Type = entry.Type,
					Class = entry.Class,
					Level = entry.Level,
					Shop = entry.Shop,
					Gold = entry.Gold,
					Cash = entry.Cash,
					PurchaseQuantity = entry.Quantity,
					Renewable = entry.Renewable,
					PeriodMinutes = entry.PeriodMinutes,
					AutoPermanentDays = entry.AutoPermanentDays,
					PostType = entry.PostType,
					BulkPurchase = entry.BulkPurchase,
					ComposeGroup = entry.ComposeGroup,
					Extractable = entry.Extractable,
					MaxEnchant = entry.MaxEnchant,
					Undissolvable = entry.Undissolvable,
					EnchantTarget = entry.EnchantTarget,
					Name = entry.Name,
					EventPointPrice = entry.EventPointPrice,
					GoldDays = entry.GoldDays,
					CashDays = entry.CashDays,
					EventDays = entry.EventDays,
					Dyeable = entry.Dyeable,
					ClanPointPrice = entry.ClanPointPrice,
					ClanDays = entry.ClanDays
				};
				definitions[entry.Id] = value;
				list.Add(value);
				ApplyMembers(value, entry.Members);
			}
			else
			{
				value.Type = entry.Type;
				value.Class = entry.Class;
				value.Level = entry.Level;
				value.Shop = entry.Shop;
				value.Gold = entry.Gold;
				value.Cash = entry.Cash;
				value.PurchaseQuantity = entry.Quantity;
				value.Renewable = entry.Renewable;
				value.PeriodMinutes = entry.PeriodMinutes;
				value.AutoPermanentDays = entry.AutoPermanentDays;
				value.PostType = entry.PostType;
				value.BulkPurchase = entry.BulkPurchase;
				value.ComposeGroup = entry.ComposeGroup;
				value.Extractable = entry.Extractable;
				value.MaxEnchant = entry.MaxEnchant;
				value.Undissolvable = entry.Undissolvable;
				value.EnchantTarget = entry.EnchantTarget;
				value.Name = entry.Name;
				value.EventPointPrice = entry.EventPointPrice;
				value.GoldDays = entry.GoldDays;
				value.CashDays = entry.CashDays;
				value.EventDays = entry.EventDays;
				value.Dyeable = entry.Dyeable;
				value.ClanPointPrice = entry.ClanPointPrice;
				value.ClanDays = entry.ClanDays;
				ApplyMembers(value, entry.Members);
				num++;
			}
		}
		return new ApplyResult(num, list);
	}

	private static void ApplyMembers(ItemDef item, int[]? members)
	{
		if (members != null && members.Length == 6)
		{
			item.Hit1 = members[0];
			item.Hit2 = members[1];
			item.Hit3 = members[2];
			item.Hit4 = members[3];
			item.CHit = members[4];
			item.Ap = members[5];
		}
	}
}
