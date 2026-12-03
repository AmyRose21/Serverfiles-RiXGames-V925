using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.IO;
using System.Text;
using RakionServer.Common;
using RakionServer.World.CharSelect;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class EffectFrames925
{
	public const byte LuckyKeysGiven = 3;

	public const byte LuckyKeysSet = 0;

	public const int ServerPopupMaxLength = 250;

	public static byte[] TimedEffect(TimedEffect effect, uint expiry)
	{
		ushort num;
		switch (effect)
		{
		case RakionServer.World.Domain.TimedEffect.AutoEnchant:
			return AutoEnchant(expiry);
		case RakionServer.World.Domain.TimedEffect.NoLevelLimit:
			num = 232;
			break;
		case RakionServer.World.Domain.TimedEffect.BonusPack:
			num = 278;
			break;
		case RakionServer.World.Domain.TimedEffect.ExpPack:
			num = 280;
			break;
		case RakionServer.World.Domain.TimedEffect.CreatureExpPack:
			num = 292;
			break;
		default:
			num = 293;
			break;
		}
		ushort value = num;
		byte[] array = new byte[6];
		BinaryPrimitives.WriteUInt16LittleEndian(array, value);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), expiry);
		return array;
	}

	public static byte[] AutoEnchant(uint expiry)
	{
		byte[] obj = new byte[8] { 236, 0, 15, 99, 0, 0, 0, 0 };
		BinaryPrimitives.WriteUInt32LittleEndian(obj.AsSpan(4), expiry);
		return obj;
	}

	public static byte[] LuckyKeys(byte type, uint keys)
	{
		byte[] array = new byte[7];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 345);
		array[2] = type;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(3), keys);
		return array;
	}

	public static byte[] TutorialQuestSeen()
	{
		return new byte[6] { 47, 1, 0, 3, 255, 0 };
	}

	public static byte[] EventNoticeSeen()
	{
		return new byte[10] { 99, 1, 0, 0, 0, 5, 1, 0, 0, 0 };
	}

	public static byte[] ServerPopup(string text)
	{
		byte[] bytes = GameText.GetBytes(GameText.Clamp(text, 250));
		byte[] array = new byte[2 + bytes.Length + 1];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 358);
		bytes.CopyTo(array, 2);
		return array;
	}

	public static byte[] EventTickets(uint free, uint eventTickets)
	{
		byte[] array = new byte[11];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 314);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(3), free);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(7), eventTickets);
		return array;
	}

	public static byte[] TicketsAdded(ushort itemId, ushort count)
	{
		byte[] array = new byte[11];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 348);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(2), itemId);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(4), count);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(6), 2);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(8), 2);
		array[10] = 1;
		return array;
	}

	public static byte[] CreatureCombo(ReadOnlySpan<int> creatureItemIds, IReadOnlyList<StageJewelryBonus.Percent> tiers)
	{
		byte[] array = new byte[44];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 304);
		for (int i = 0; i < 3; i++)
		{
			ushort value = (ushort)((i < creatureItemIds.Length) ? checked((ushort)creatureItemIds[i]) : 0);
			BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(2 + i * 2), value);
			if (i < tiers.Count)
			{
				uint num = (ushort)tiers[i].Exp;
				uint num2 = (ushort)tiers[i].Gold;
				BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(8 + i * 12), num | (num2 << 16));
			}
		}
		return array;
	}

	public static byte[] CreatureComboFlags(ReadOnlySpan<int> comboItemIds, ReadOnlySpan<int> equipped)
	{
		byte[] array = new byte[5];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 306);
		for (int i = 0; i < 3 && i < comboItemIds.Length; i++)
		{
			array[2 + i] = (equipped.Contains(comboItemIds[i]) ? ((byte)1) : ((byte)0));
		}
		return array;
	}

	public static byte[] ClassAdvanced(byte advance, ushort x, ushort y)
	{
		byte[] obj = new byte[7] { 207, 0, advance, 0, 0, 0, 0 };
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(3), x);
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(5), y);
		return obj;
	}

	public static byte[] CharacterProgress(CharSummary c)
	{
		using MemoryStream memoryStream = new MemoryStream();
		using BinaryWriter binaryWriter = new BinaryWriter(memoryStream);
		binaryWriter.Write((ushort)193);
		binaryWriter.Write(c.CharacterId);
		byte[] array = new byte[13];
		Encoding.ASCII.GetBytes(c.Name, 0, Math.Min(c.Name.Length, 12), array, 0);
		binaryWriter.Write(array);
		binaryWriter.Write(c.Win);
		binaryWriter.Write(c.Lose);
		binaryWriter.Write(c.Draw);
		binaryWriter.Write((byte)c.ClassRank);
		binaryWriter.Write((uint)c.Auth);
		binaryWriter.Write(c.TotalRank);
		binaryWriter.Write(c.Class);
		binaryWriter.Write(c.Class);
		binaryWriter.Write(c.Level);
		binaryWriter.Write(c.Exp);
		binaryWriter.Write(c.LevelPoint);
		for (int i = 0; i < 10; i++)
		{
			binaryWriter.Write((ushort)((i < c.Stats.Length) ? c.Stats[i] : 0));
		}
		binaryWriter.Write(c.StatBuff);
		binaryWriter.Write(new byte[20]);
		return memoryStream.ToArray();
	}
}
