using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

internal static class PlayerInfoFrames925
{
	public readonly record struct Profile(string Name, string Clan, byte CharClass, byte Level, byte Advance, TimedEffects Effects, KillRanking Kills = default(KillRanking));

	public const ushort Opcode = 205;

	public const byte Shown = 0;

	public const byte NotFound = 1;

	public const int SlotCount = 17;

	private const int NameOffset = 1;

	private const int NameLength = 14;

	private const int ClanOffset = 15;

	private const int ClanLength = 13;

	private const int ClassOffset = 29;

	private const int LevelOffset = 30;

	private const int AdvanceOffset = 31;

	private const int NoLevelLimitOffset = 38;

	private const int EffectsOffset = 46;

	private const int CountOffset = 66;

	private const int RowLength = 56;

	private const int TrailerLength = 20;

	public static byte[] Failure(byte result)
	{
		byte[] array = new byte[89];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 205);
		array[2] = result;
		return array;
	}

	public static byte[] Info(Profile who, IReadOnlyList<byte[]?> rows)
	{
		List<int> list = new List<int>();
		for (int i = 0; i < Math.Min(rows.Count, 17); i++)
		{
			byte[] array = rows[i];
			if (array != null && array.Length == 56)
			{
				list.Add(i);
			}
		}
		byte[] array2 = new byte[69 + list.Count * 57 + 20];
		BinaryPrimitives.WriteUInt16LittleEndian(array2, 205);
		Span<byte> span = array2.AsSpan(2);
		span[0] = 0;
		WriteText(span.Slice(1, 14), who.Name);
		WriteText(span.Slice(15, 13), who.Clan);
		span[29] = who.CharClass;
		span[30] = who.Level;
		span[31] = who.Advance;
		ref Span<byte> reference = ref span;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(38, reference.Length - 38), who.Effects.NoLevelLimit);
		uint[] array3 = new uint[5]
		{
			who.Effects.AutoEnchant,
			who.Effects.BonusPack,
			who.Effects.ExpPack,
			who.Effects.CreatureExpPack,
			who.Effects.ItemRental
		};
		for (int j = 0; j < array3.Length; j++)
		{
			reference = ref span;
			int num = 46 + j * 4;
			BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(num, reference.Length - num), array3[j]);
		}
		span[66] = (byte)list.Count;
		int num2 = 67;
		foreach (int item in list)
		{
			span[num2] = (byte)item;
			byte[]? source = rows[item];
			reference = ref span;
			int num = num2 + 1;
			source.CopyTo(reference.Slice(num, reference.Length - num));
			num2 += 57;
		}
		uint[] array4 = new uint[5]
		{
			0u,
			who.Kills.TotalKills,
			who.Kills.TotalRank,
			who.Kills.DailyMax,
			who.Kills.DailyRank
		};
		for (int k = 0; k < array4.Length; k++)
		{
			reference = ref span;
			int num = num2 + k * 4;
			BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(num, reference.Length - num), array4[k]);
		}
		return array2;
	}

	private static void WriteText(Span<byte> field, string text)
	{
		GameText.Write(text, field.Slice(0, field.Length - 1));
	}
}
