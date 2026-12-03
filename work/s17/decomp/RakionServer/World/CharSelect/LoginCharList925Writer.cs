using System;
using System.Buffers.Binary;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;
using RakionServer.World.Domain;

namespace RakionServer.World.CharSelect;

public static class LoginCharList925Writer
{
	private const int PrimarySlotCount = 4;

	private const int StageRankCount = 100;

	private const int BuddyIpOffset = 66;

	private const int BuddyIpCapacity = 16;

	private const int BuddyPortOffset = 82;

	private const int DissolvePointsOffset = 52;

	private const int RandomRollsOffset = 56;

	private const int DissolveMaxOffset = 60;

	private const int StageLevelFreeOffset = 5;

	private const int RelayCountOffset = 84;

	private const int RelayIpOffset = 85;

	private const int RelayPortOffset = 89;

	public const int LadderFlagOffset = 9;

	public static byte[] BuildAdditional(CharList list, ushort relayPort, byte bagCount = 1, BuddyEndpoint? buddy = null, RefineState? refine = null, bool ladder = false, IPAddress? relayAddress = null)
	{
		ValidateSlots(list);
		using MemoryStream memoryStream = new MemoryStream();
		using BinaryWriter binaryWriter = new BinaryWriter(memoryStream);
		binaryWriter.Write((ushort)13);
		WriteSlots(binaryWriter, list, 4, list.SlotCount);
		binaryWriter.Write(BuildAdditional(relayPort, bagCount, buddy, refine, ladder, list.StageLevelFreeMarker, relayAddress).AsSpan(2));
		return memoryStream.ToArray();
	}

	public static byte[] BuildAdditional(ushort relayPort, byte bagCount = 1, BuddyEndpoint? buddy = null, RefineState? refine = null, bool ladder = false, uint stageLevelFreeMarker = 0u, IPAddress? relayAddress = null)
	{
		if (bagCount < 1 || bagCount > 5)
		{
			throw new ArgumentOutOfRangeException("bagCount", "v925 admite entre una y cinco cajas.");
		}
		byte[] array = new byte[117];
		array[0] = 13;
		array[2] = bagCount;
		if (ladder)
		{
			array[11] = 1;
		}
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(7), stageLevelFreeMarker);
		array[86] = 1;
		byte[] addressBytes = (relayAddress ?? IPAddress.Loopback).MapToIPv4().GetAddressBytes();
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(87), BinaryPrimitives.ReadUInt32BigEndian(addressBytes));
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(91), relayPort);
		if (buddy.HasValue)
		{
			BuddyEndpoint valueOrDefault = buddy.GetValueOrDefault();
			WriteBuddyEndpoint(array.AsSpan(2), valueOrDefault);
		}
		WriteRefineGauge(array.AsSpan(2), refine ?? RefineState.Empty);
		return array;
	}

	private static void WriteRefineGauge(Span<byte> tail, RefineState refine)
	{
		BinaryPrimitives.WriteUInt32LittleEndian(tail.Slice(52), (uint)Math.Max(0, refine.Points));
		BinaryPrimitives.WriteUInt32LittleEndian(tail.Slice(56), (uint)Math.Max(0, refine.Rolls));
		BinaryPrimitives.WriteUInt16LittleEndian(tail.Slice(60), 100);
	}

	private static void WriteBuddyEndpoint(Span<byte> tail, BuddyEndpoint endpoint)
	{
		if (endpoint.Port == 0 || endpoint.Ip.Length == 0 || endpoint.Ip.Length >= 16 || endpoint.Ip.Any((char ch) => ch == '\0' || ch > '\u007f'))
		{
			throw new ArgumentException("Dirección del Buddy fuera de los límites de v925 (lstrcpyA a 16 B).");
		}
		Encoding.ASCII.GetBytes(endpoint.Ip, tail.Slice(66, 16));
		BinaryPrimitives.WriteUInt16LittleEndian(tail.Slice(82), endpoint.Port);
	}

	public static byte[] Build(CharList list)
	{
		ClanLoginSnapshot clan = list.Clan;
		if (Encoding.ASCII.GetByteCount(clan.Name) > 12 || Encoding.ASCII.GetByteCount(clan.MasterCharacterName) > 12 || clan.Name.Contains('\0') || clan.MasterCharacterName.Contains('\0'))
		{
			throw new ArgumentException("Nombre de clan o maestro fuera de los límites de v925 (lstrcpyA a 13 B).");
		}
		if (Encoding.ASCII.GetByteCount(list.DisplayName) > 12 || list.DisplayName.Contains('\0'))
		{
			throw new ArgumentException("Nombre de cuenta fuera de los límites de v925.");
		}
		ValidateSlots(list);
		using MemoryStream memoryStream = new MemoryStream();
		using BinaryWriter binaryWriter = new BinaryWriter(memoryStream);
		binaryWriter.Write((ushort)12);
		binaryWriter.Write((byte)0);
		binaryWriter.Write(0u);
		binaryWriter.Write(list.NetworkSlot);
		binaryWriter.Write(list.UdpSessionKey);
		binaryWriter.Write(list.ServerTimeMarker);
		binaryWriter.Write(0u);
		binaryWriter.Write(clan.Id);
		binaryWriter.Write(Encoding.ASCII.GetBytes(clan.Name));
		binaryWriter.Write((byte)0);
		binaryWriter.Write((byte)((clan.Id != 0) ? Math.Min(clan.Grade, (byte)4) : 0));
		binaryWriter.Write(clan.Win);
		binaryWriter.Write(clan.Lose);
		binaryWriter.Write(clan.Draw);
		binaryWriter.Write(clan.Exp);
		binaryWriter.Write(0u);
		binaryWriter.Write(clan.Rank);
		binaryWriter.Write(clan.Members);
		binaryWriter.Write(new byte[12]);
		binaryWriter.Write(Encoding.ASCII.GetBytes(clan.MasterCharacterName));
		binaryWriter.Write((byte)0);
		binaryWriter.Write(clan.Emblem.Background);
		binaryWriter.Write(clan.Emblem.Ribbon);
		binaryWriter.Write(clan.Emblem.Pattern);
		binaryWriter.Write(new byte[5]);
		binaryWriter.Write(Encoding.ASCII.GetBytes(list.DisplayName));
		binaryWriter.Write((byte)0);
		binaryWriter.Write(list.PowerTimeMarker);
		binaryWriter.Write(list.PowerLevelPoint);
		binaryWriter.Write(new byte[4]);
		binaryWriter.Write((byte)0);
		binaryWriter.Write(list.PowerPackMarker);
		binaryWriter.Write(list.Cash);
		binaryWriter.Write(list.SlotCount);
		binaryWriter.Write((byte)0);
		binaryWriter.Write((byte)0);
		WriteSlots(binaryWriter, list, 0, Math.Min(4, (int)list.SlotCount));
		return memoryStream.ToArray();
	}

	private static void ValidateSlots(CharList list)
	{
		CharList list2 = list;
		if (list2.SlotCount < 1 || list2.SlotCount > 6)
		{
			throw new ArgumentException("v925 admite entre una y seis casillas.");
		}
		if (list2.Chars.Any((CharSummary c) => c.Slot >= list2.SlotCount) || list2.Chars.Select((CharSummary c) => c.Slot).Distinct().Count() != list2.Chars.Count)
		{
			throw new ArgumentException("Casillas de personajes fuera de los límites de v925.");
		}
	}

	private static void WriteSlots(BinaryWriter writer, CharList list, int first, int end)
	{
		while (first < end)
		{
			CharSummary charSummary = list.Chars.SingleOrDefault((CharSummary c) => c.Slot == first);
			if (charSummary == null)
			{
				writer.Write(0u);
			}
			else
			{
				WriteCharacter(writer, charSummary);
			}
			first++;
		}
	}

	private static void WriteCharacter(BinaryWriter w, CharSummary c)
	{
		if (c.CharacterId <= 0 || c.Name.Length > 12 || c.Name.Contains('\0') || c.Name.Any((char ch) => ch > '\u007f') || c.Class >= 6)
		{
			throw new ArgumentException("Personaje fuera de los límites de v925.");
		}
		w.Write(c.CharacterId);
		w.Write(Encoding.ASCII.GetBytes(c.Name));
		w.Write((byte)0);
		w.Write(EquipmentRules.CharacterGender(c.Class));
		w.Write(c.Win);
		w.Write(c.Lose);
		w.Write(c.Draw);
		w.Write((byte)c.ClassRank);
		w.Write((uint)c.Auth);
		w.Write(c.TotalRank);
		w.Write(c.Class);
		w.Write(c.Class);
		w.Write(c.Level);
		w.Write(c.Exp);
		w.Write(c.LevelPoint);
		for (int i = 0; i < 10; i++)
		{
			w.Write((ushort)((i < c.Stats.Length) ? c.Stats[i] : 0));
		}
		byte[] array = new byte[28];
		c.Kills.Write(array);
		w.Write(array);
		CharacterCompanionPreview companion = c.Companion;
		if ((object)companion != null)
		{
			w.Write((byte)1);
			w.Write(companion.Slot);
			w.Write(companion.ItemId);
			w.Write(companion.Level);
			w.Write((ushort)0);
			w.Write((ushort)0);
			w.Write((ushort)0);
			w.Write((ushort)0);
			w.Write(companion.Serial);
			w.Write(companion.SerialType);
		}
		else
		{
			w.Write((byte)0);
		}
		w.Write(c.StatBuff);
		w.Write(c.StatBuffExpiry);
		for (int j = 0; j < 10; j++)
		{
			w.Write((ushort)0);
		}
		w.Write((byte)0);
		w.Write((ushort)0);
		w.Write(0u);
		for (int k = 0; k < 100; k++)
		{
			w.Write((byte)((k < c.StageRanks.Length) ? c.StageRanks[k] : 0));
		}
		w.Write(c.Class);
		w.Write(Math.Min(c.Advance, (byte)1));
		w.Write(c.Effects.NoLevelLimit);
		w.Write(CharacterStatRules.AllocationLimit(c.StatExtensionExpiry != 0));
		w.Write(c.StatExtensionExpiry);
		w.Write(c.Effects.AutoEnchant);
		w.Write(c.Effects.BonusPack);
		w.Write(c.Effects.ExpPack);
		w.Write(c.Effects.CreatureExpPack);
		w.Write(c.Effects.ItemRental);
		w.Write(new byte[22]);
	}
}
