using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.Net;
using System.Text;
using RakionServer.Common;
using RakionServer.World.Database;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class LobbyFrames
{
	public const string ChannelName = "channel01";

	private static readonly byte[] GameGuardChallenge = new byte[16]
	{
		78, 149, 221, 41, 206, 58, 85, 219, 32, 182,
		173, 151, 166, 92, 192, 28
	};

	private const string SystemPresentSender = "RiXGames";

	private const string SystemPresentNote = "Have a great day!";

	internal const int CharacterDeleteAck925BodyLength = 42;

	internal const byte CharacterDeleteNoAlphaBit = byte.MaxValue;

	public const int RoomCreateAck925PayloadLength = 1403;

	private const int RoomCreateAck925SignatureLength = 33;

	public static byte[] GameGuard()
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(16);
		packetWriter.WriteBytes(GameGuardChallenge);
		packetWriter.WriteBytes(new byte[6]);
		return packetWriter.ToArray();
	}

	public static byte[] CharacterCreateAck(CharacterCreateStatus status, int characterId)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(18);
		packetWriter.WriteByte((int)status);
		if (status == CharacterCreateStatus.Success)
		{
			packetWriter.WriteInt32(characterId);
			packetWriter.WriteByte(0);
		}
		return packetWriter.ToArray();
	}

	public static byte[] CharacterStateClearAck(CharacterStateClearResult result)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(27);
		packetWriter.WriteByte((int)result.Status);
		if (result.Status == CharacterStateClearStatus.Success)
		{
			packetWriter.WriteInt32(result.Cash);
			packetWriter.WriteWord(result.LevelPoint);
			packetWriter.WriteWord(result.PowerLevelPoint);
			WritePresents(packetWriter, result.Presents);
		}
		return packetWriter.ToArray();
	}

	public static byte[] CharacterRename925Ack(CharacterRenameStatus status, string name)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(28);
		packetWriter.WriteByte((int)status);
		if (status == CharacterRenameStatus.Success)
		{
			packetWriter.WriteCString(name);
		}
		return packetWriter.ToArray();
	}

	public static byte[] CharacterRenameAck(CharacterRenameResult result)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(28);
		packetWriter.WriteByte((int)result.Status);
		if (result.Status == CharacterRenameStatus.Success)
		{
			packetWriter.WriteInt32(result.Cash);
			packetWriter.WriteCString(result.Name);
			WritePresents(packetWriter, result.Presents);
		}
		return packetWriter.ToArray();
	}

	public static byte[] BagPurchaseAck925(EntitlementPurchaseResult result)
	{
		return EntitlementPurchaseAck925(50, result);
	}

	public static byte[] CharacterSlotPurchaseAck925(EntitlementPurchaseResult result)
	{
		return EntitlementPurchaseAck925(53, result);
	}

	private static byte[] EntitlementPurchaseAck925(ushort opcode, EntitlementPurchaseResult result)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(opcode);
		packetWriter.WriteByte((int)result.Status);
		packetWriter.WriteByte((result.Status == EntitlementPurchaseStatus.Success) ? result.Value : 0);
		packetWriter.WriteBytes(new byte[(12 - packetWriter.Length % 12) % 12]);
		return packetWriter.ToArray();
	}

	public static byte[] PotionSlotPurchaseAck(PotionSlotPurchaseResult result)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(111);
		bool flag = result.Status == EntitlementPurchaseStatus.Success;
		packetWriter.WriteByte((int)result.Status);
		packetWriter.WriteByte(flag ? result.PotionSlots : 0);
		packetWriter.WriteBytes(new byte[(12 - packetWriter.Length % 12) % 12]);
		return packetWriter.ToArray();
	}

	public static byte[] StageRankClearAck(StageRankClearResult result)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(112);
		packetWriter.WriteByte((int)((result.Status == StageEntitlementStatus.NotEligible) ? StageEntitlementStatus.Failed : result.Status));
		packetWriter.WriteBytes(new byte[(12 - packetWriter.Length % 12) % 12]);
		return packetWriter.ToArray();
	}

	public static byte[] StageLevelFreeAck(StageLevelFreeResult result)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(113);
		PacketWriter packetWriter2 = packetWriter;
		packetWriter2.WriteByte(result.Status switch
		{
			StageEntitlementStatus.Success => 0, 
			StageEntitlementStatus.NotEligible => 2, 
			_ => 1, 
		});
		packetWriter.WriteUInt32((result.Status == StageEntitlementStatus.Success) ? result.MinuteMarker : 0u);
		packetWriter.WriteBytes(new byte[(12 - packetWriter.Length % 12) % 12]);
		return packetWriter.ToArray();
	}

	public static byte[] PowerUserPurchaseAck(PowerUserPurchaseResult result, byte cell = 0)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(52).WriteByte((int)result.Status);
		if (result.Status == PowerUserPurchaseStatus.Success)
		{
			packetWriter.WriteByte(0);
			packetWriter.WriteByte(cell);
			packetWriter.WriteUInt32(result.PowerTimeMarker);
			packetWriter.WriteUInt32(checked((uint)result.PowerLevelPoints));
		}
		return packetWriter.ToArray();
	}

	private static void WritePresents(PacketWriter writer, int[]? presents)
	{
		int num = Math.Min(4, (presents != null) ? presents.Length : 0);
		writer.WriteByte(num);
		for (int i = 0; i < num; i++)
		{
			writer.WriteInt32(presents[i]);
		}
	}

	public static byte[] PresentNotification(int[] itemIds, string accountName)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(106);
		int num = Math.Min(255, itemIds.Length);
		packetWriter.WriteByte(num);
		for (int i = 0; i < num; i++)
		{
			packetWriter.WriteInt32(itemIds[i]);
		}
		packetWriter.WriteCString(accountName);
		packetWriter.WriteBytes(new byte[(12 - packetWriter.Length % 12) % 12]);
		return packetWriter.ToArray();
	}

	public static byte[] PresentPeek925(PresentPeekResult result)
	{
		bool flag = result.Status == PresentPeekStatus.Success && result.PendingId > 0;
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(107);
		packetWriter.WriteByte((!flag) ? 2 : 0);
		packetWriter.WriteInt32(flag ? result.PendingId : 0);
		packetWriter.WriteInt32(flag ? result.ItemId : 0);
		packetWriter.WriteByte(flag ? result.ItemLevel : 0);
		packetWriter.WriteByte(0);
		packetWriter.WriteUInt32(flag ? result.LimitTime : 0u);
		packetWriter.WriteWord(0);
		packetWriter.WriteBytes(new byte[(12 - packetWriter.Length % 12) % 12]);
		return packetWriter.ToArray();
	}

	public static byte[] PresentDetail925(PresentPeekResult result)
	{
		bool flag = result.Status == PresentPeekStatus.Success && result.PendingId > 0;
		bool flag2 = flag && string.IsNullOrEmpty(result.Sender);
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(156);
		packetWriter.WriteByte((!flag) ? 2 : 0);
		packetWriter.WriteInt32(flag ? result.PendingId : 0);
		packetWriter.WriteWord(flag ? checked((ushort)result.ItemId) : 0);
		packetWriter.WriteByte(flag ? result.ItemLevel : 0);
		packetWriter.WriteUInt32(0u);
		packetWriter.WriteUInt32(flag ? result.LimitTime : 0u);
		WriteClientText(packetWriter, flag2 ? "RiXGames" : (flag ? result.Sender : ""), 12);
		WriteClientText(packetWriter, flag2 ? "Have a great day!" : (flag ? result.Note : ""), 50);
		packetWriter.WriteBytes(new byte[7]);
		packetWriter.WriteBytes(new byte[(12 - packetWriter.Length % 12) % 12]);
		return packetWriter.ToArray();
	}

	private static void WriteClientText(PacketWriter w, string text, int maxBytes)
	{
		Encoding encoding = GameText.OrOriginal(Encoding.Latin1);
		w.WriteBytes(encoding.GetBytes(GameText.Clamp(text, maxBytes, encoding)));
		w.WriteByte(0);
	}

	public static byte[] PresentPage(PresentPageRows page)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(179);
		packetWriter.WriteByte(0);
		packetWriter.WriteByte(page.Page);
		packetWriter.WriteByte(page.LastPage);
		PresentPageRow[] array = page.Rows ?? Array.Empty<PresentPageRow>();
		int num = Math.Min(10, array.Length);
		packetWriter.WriteByte(num);
		for (int i = 0; i < num; i++)
		{
			packetWriter.WriteByte(1);
			packetWriter.WriteInt32(array[i].PendingId);
			packetWriter.WriteWord(checked((ushort)array[i].ItemId));
			packetWriter.WriteUInt32(array[i].ExpiryMarker);
		}
		packetWriter.WriteBytes(new byte[(12 - packetWriter.Length % 12) % 12]);
		return packetWriter.ToArray();
	}

	public static byte[] PresentAccept925(IReadOnlyList<PresentAccept925Entry> entries)
	{
		int num = Math.Min(10, entries.Count);
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(180);
		packetWriter.WriteByte(0);
		packetWriter.WriteByte(num);
		byte[] array = new byte[56];
		for (int i = 0; i < num; i++)
		{
			PresentAccept925Entry presentAccept925Entry = entries[i];
			Shop925Writer.StorageRecord? record = presentAccept925Entry.Record;
			if (record.HasValue)
			{
				Shop925Writer.StorageRecord valueOrDefault = record.GetValueOrDefault();
				packetWriter.WriteByte(0);
				packetWriter.WriteByte(presentAccept925Entry.Row);
				packetWriter.WriteByte(valueOrDefault.Slot);
				Array.Clear(array);
				Shop925Writer.WriteStorageRecord(array, valueOrDefault);
				packetWriter.WriteBytes(array);
			}
			else
			{
				packetWriter.WriteByte((presentAccept925Entry.Flag == 0) ? 1 : presentAccept925Entry.Flag);
			}
		}
		packetWriter.WriteBytes(new byte[(12 - packetWriter.Length % 12) % 12]);
		return packetWriter.ToArray();
	}

	public static byte[] PresentReject925(IReadOnlyList<(byte Row, byte Flag)> entries)
	{
		int num = Math.Min(10, entries.Count);
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(181);
		packetWriter.WriteByte(num);
		for (int i = 0; i < num; i++)
		{
			packetWriter.WriteByte(entries[i].Row);
			packetWriter.WriteByte(entries[i].Flag);
		}
		packetWriter.WriteBytes(new byte[(12 - packetWriter.Length % 12) % 12]);
		return packetWriter.ToArray();
	}

	public static byte[] PresentAcceptAck(PresentAcceptResult result)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(108);
		packetWriter.WriteByte((int)result.Status);
		packetWriter.WriteInt32(result.ResponseValue);
		packetWriter.WriteBytes(new byte[(12 - packetWriter.Length % 12) % 12]);
		return packetWriter.ToArray();
	}

	public static byte[] PresentDisposeAck(PresentDisposeResult result)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(109);
		packetWriter.WriteByte((int)result.Status);
		packetWriter.WriteBytes(new byte[(12 - packetWriter.Length % 12) % 12]);
		return packetWriter.ToArray();
	}

	public static byte[] CharacterDeleteAck(byte status, ClanLoginSnapshot? clan = null)
	{
		byte[] array = new byte[44];
		array[0] = 19;
		Span<byte> span = array.AsSpan(2);
		span[0] = status;
		if (status == 0)
		{
			ClanLoginSnapshot clanLoginSnapshot = clan ?? ClanLoginSnapshot.Empty;
			bool flag = clanLoginSnapshot.Id > 0;
			BinaryPrimitives.WriteInt32LittleEndian(span.Slice(1, 4), flag ? clanLoginSnapshot.Id : 0);
			if (flag)
			{
				WriteFixedAscii(span.Slice(5, 13), clanLoginSnapshot.Name);
				BinaryPrimitives.WriteUInt32LittleEndian(span.Slice(18, 4), clanLoginSnapshot.Rank);
				span[22] = (byte)Math.Min(clanLoginSnapshot.Members, (ushort)255);
				WriteFixedAscii(span.Slice(24, 13), clanLoginSnapshot.MasterCharacterName);
			}
		}
		span[41] = byte.MaxValue;
		return array;
	}

	private static void WriteFixedAscii(Span<byte> field, string value)
	{
		field.Clear();
		int bytes = Encoding.ASCII.GetBytes(value.AsSpan(0, Math.Min(value.Length, field.Length - 1)), field);
		field[Math.Min(bytes, field.Length - 1)] = 0;
	}

	public static byte[] BuddyNameAck(byte status, string buddyName)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(21);
		packetWriter.WriteByte(status);
		packetWriter.WriteCString(buddyName);
		return packetWriter.ToArray();
	}

	public static byte[] CharacterIdentityLookup(CharacterIdentityLookupStatus status, string accountId, string buddyName)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(25);
		packetWriter.WriteByte((int)status).WriteCString(accountId).WriteCString(buddyName);
		return packetWriter.ToArray();
	}

	public static byte[] GameListEmpty()
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(54);
		packetWriter.WriteByte(0);
		packetWriter.WriteBytes(new byte[9]);
		return packetWriter.ToArray();
	}

	public static byte[] GameList(IReadOnlyList<RoomListSnapshot> fields)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(54);
		packetWriter.WriteByte((byte)Math.Min(fields.Count, 10));
		for (int i = 0; i < fields.Count && i < 10; i++)
		{
			packetWriter.WriteBytes(RoomListFrames.Entry925(fields[i]));
		}
		int num = (12 - packetWriter.Length % 12) % 12;
		packetWriter.WriteBytes(new byte[num]);
		return packetWriter.ToArray();
	}

	public static byte[] SessionInfo(byte channelSlot, ushort sessionSlot, ChannelPresenceRecord player)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(31);
		packetWriter.WriteByte(0);
		packetWriter.WriteByte(channelSlot);
		packetWriter.WriteWord(sessionSlot);
		WritePresence(packetWriter, player);
		packetWriter.WriteByte(0);
		PadLobbyBlock(packetWriter);
		return packetWriter.ToArray();
	}

	public static byte[] SessionInfo(ushort sessionSlot, string name)
	{
		return SessionInfo(0, sessionSlot, new ChannelPresenceRecord(name, 1, 0, 0));
	}

	public static byte[] ChannelList(byte type, byte ownerSlot, string channelName, string password, IReadOnlyList<ChannelMemberRecord> members)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(30);
		packetWriter.WriteByte(type);
		packetWriter.WriteByte((byte)Math.Min(255, members.Count));
		packetWriter.WriteByte(ownerSlot);
		packetWriter.WriteCString(channelName);
		packetWriter.WriteCString(password);
		for (int i = 0; i < members.Count && i < 255; i++)
		{
			ChannelMemberRecord channelMemberRecord = members[i];
			packetWriter.WriteByte(channelMemberRecord.ChannelSlot);
			packetWriter.WriteWord(channelMemberRecord.SessionSlot);
			WritePresence(packetWriter, channelMemberRecord.Player);
		}
		PadLobbyBlock(packetWriter);
		return packetWriter.ToArray();
	}

	public static byte[] ChannelList(ushort sessionSlot, string name)
	{
		return ChannelList(0, 100, "channel01", "", new ChannelMemberRecord[1]
		{
			new ChannelMemberRecord(0, sessionSlot, new ChannelPresenceRecord(name, 1, 0, 0))
		});
	}

	public static byte[] ChannelExit(byte channelSlot)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(32).WriteByte(channelSlot);
		PadLobbyBlock(packetWriter);
		return packetWriter.ToArray();
	}

	public static byte[] ChannelChat(byte channelSlot, string text)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(34).WriteByte(channelSlot).WriteByte(0);
		packetWriter.WriteBytes(GameText.GetBytes(GameText.Clamp(text, 128)));
		packetWriter.WriteByte(0);
		PadLobbyBlock(packetWriter);
		return packetWriter.ToArray();
	}

	public static byte[] Notice(string text)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(99);
		packetWriter.WriteBytes(GameText.GetBytes(GameText.Clamp(text, 128)));
		packetWriter.WriteByte(0);
		PadLobbyBlock(packetWriter);
		return packetWriter.ToArray();
	}

	public static byte[] ChannelOwner(byte channelSlot)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(40).WriteByte(channelSlot);
		PadLobbyBlock(packetWriter);
		return packetWriter.ToArray();
	}

	public static byte[] RoomCreateAck925(ushort seat, byte status, string signature = "", byte[]? roomInfo = null, byte masterPowerUser = 0)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(59);
		packetWriter.WriteByte(status);
		packetWriter.WriteWord(seat);
		byte[] array = new byte[1366];
		if (roomInfo != null && roomInfo.Length != 0)
		{
			Array.Copy(roomInfo, array, Math.Min(roomInfo.Length, array.Length));
		}
		packetWriter.WriteBytes(array);
		packetWriter.WriteFixed(signature, 33);
		packetWriter.WriteByte(masterPowerUser);
		return packetWriter.ToArray();
	}

	public static byte[] MatchStartAck()
	{
		return MatchStartAck(0);
	}

	public static byte[] MatchStartAck(byte status)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(67);
		packetWriter.WriteByte(status);
		packetWriter.WriteBytes(new byte[9]);
		return packetWriter.ToArray();
	}

	public static byte[] StageEndResult(byte resultType)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(74);
		packetWriter.WriteByte(resultType);
		packetWriter.WriteByte(1);
		packetWriter.WriteByte(1);
		packetWriter.WriteByte(0);
		packetWriter.WriteBytes(new byte[6]);
		return packetWriter.ToArray();
	}

	public static byte[] RoomJoinResult(byte status)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(56).WriteByte(status).WriteBytes(new byte[9]);
		return packetWriter.ToArray();
	}

	public static byte[] QuickJoinEmpty()
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(57).WriteBytes(new byte[10]);
		return packetWriter.ToArray();
	}

	public static byte[] InventoryLeaveResult(byte status)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(45).WriteByte(status);
		return packetWriter.ToArray();
	}

	public static byte[] StageResultAck925(byte stage, byte rank, uint exp, uint gold, uint cellExp, StageBuffIcons icons = default(StageBuffIcons))
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(83);
		packetWriter.WriteByte(0);
		packetWriter.WriteByte(stage);
		packetWriter.WriteByte(rank);
		packetWriter.WriteUInt32(exp);
		packetWriter.WriteUInt32(gold);
		packetWriter.WriteUInt32(cellExp);
		packetWriter.WriteUInt32(exp);
		packetWriter.WriteUInt32(gold);
		packetWriter.WriteUInt32(cellExp);
		packetWriter.WriteUInt32(gold);
		packetWriter.WriteByte(icons.ExtraItem ? 1 : 0);
		packetWriter.WriteByte(icons.EquippedItem ? 1 : 0);
		packetWriter.WriteByte(icons.Cafe ? 1 : 0);
		packetWriter.WriteByte(icons.ExpEvent ? 1 : 0);
		return packetWriter.ToArray();
	}

	public static byte[] MatchEnd(byte reason, string roomName)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(68);
		packetWriter.WriteByte(reason);
		packetWriter.WriteByte(0);
		packetWriter.WriteUInt32(1u);
		packetWriter.WriteBytes(GameText.GetBytes(roomName));
		return packetWriter.ToArray();
	}

	public static byte[] Endpoints(IPEndPoint endpoint1, IPEndPoint endpoint2)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(14);
		packetWriter.WriteByte(0);
		NetworkEndpointCodec.Write(packetWriter, endpoint1);
		NetworkEndpointCodec.Write(packetWriter, endpoint2);
		return packetWriter.ToArray();
	}

	private static void WritePresence(PacketWriter writer, ChannelPresenceRecord player)
	{
		writer.WriteCString(player.Name);
		writer.WriteByte(player.Level);
		writer.WriteByte(player.SubStatus);
		writer.WriteInt32(player.ClanId);
		writer.WriteBytes(PresenceExtension925(player));
	}

	internal static byte[] PresenceExtension925(ChannelPresenceRecord player)
	{
		byte[] array = new byte[5];
		if (player.ClanId > 0 && player.Emblem.IsDrawable)
		{
			array[0] = player.Emblem.Background;
			array[1] = player.Emblem.Ribbon;
			array[2] = player.Emblem.Pattern;
		}
		return array;
	}

	private static void PadLobbyBlock(PacketWriter writer)
	{
		int num = (12 - writer.Length % 12) % 12;
		writer.WriteBytes(new byte[num]);
	}
}
