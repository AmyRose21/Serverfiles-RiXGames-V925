using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using RakionServer.Common;
using RakionServer.World.Database;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class WorldHandlers
{
	public delegate void Handler(HandlerContext ctx);

	private readonly record struct Entry(string Name, uint Addr, Handler Fn);

	private readonly record struct GamePointAux(byte Flag, uint MetricA, uint MetricB, uint MetricC, ushort Tail, byte Outcome);

	private const byte SubA = 1;

	private const byte SubB = 52;

	private static readonly Dictionary<ushort, Entry> Table = Build();

	private const int NoticeAuthority = 2;

	private const int ServerNoticeAuthority = 3;

	private static void Op_AchievementList925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.World.SendAchievements925Async(context.User);
		}
	}

	private static void Op_AchievementTitle925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			if (AchievementFrames925.TryParseTitle(context.Raw, out var title))
			{
				context.World.SetAchievementTitle925Async(context.User, title);
			}
			else
			{
				context.User.SendEncryptedFrame(AchievementFrames925.Status(311, 1));
			}
		}
	}

	private static bool CanChat(ClientSession u)
	{
		if (u.Status != 5 && u.SubStatus != 1)
		{
			return u.SubStatus == 52;
		}
		return true;
	}

	private static void Op_AdminBanEcho(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!CanChat(user))
		{
			user.Disconnect(11);
			return;
		}
		byte value = (byte)(ctx.P.CanRead(1) ? ctx.P.Byte() : 0);
		string text = ctx.P.CString();
		if (GameText.ByteCount(text) >= 13)
		{
			user.Disconnect(12);
			return;
		}
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteByte(value).WriteCString(text);
		user.SendMessage(1, packetWriter.ToArray());
	}

	private static void Op_AdminNotice(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!CanChat(user))
		{
			user.Disconnect(13);
			return;
		}
		if (!user.IsGm)
		{
			ctx.World.MuteForUnauthorizedNotice(user);
			return;
		}
		byte b = (byte)(ctx.P.CanRead(1) ? ctx.P.Byte() : 0);
		string text = ctx.P.CString();
		if (GameText.ByteCount(text) >= 12)
		{
			user.Disconnect(14);
			return;
		}
		string text2 = ctx.P.CString();
		if (GameText.ByteCount(text2) >= 129)
		{
			user.Disconnect(15);
			return;
		}
		byte[] payload;
		using (PacketWriter packetWriter = new PacketWriter())
		{
			packetWriter.WriteWord(99).WriteCString(text2);
			payload = packetWriter.ToArray();
		}
		AdminNoticeAudience adminNoticeAudience = new AdminNoticeAudience(b, text);
		bool flag = false;
		foreach (ClientSession session in ctx.World.Sessions)
		{
			AdminNoticeRecipient recipient = new AdminNoticeRecipient(session.Status, session.CharName, session.InField, session.FieldSecondary);
			if (session.Authenticated && adminNoticeAudience.Includes(recipient))
			{
				session.SendLobby(payload);
				flag = true;
				if (text.Length > 0)
				{
					break;
				}
			}
		}
		if (text.Length > 0)
		{
			using PacketWriter packetWriter2 = new PacketWriter();
			packetWriter2.WriteWord(5).WriteByte((!flag) ? 1 : 0);
			user.SendLobby(packetWriter2.ToArray());
		}
		Log.Info("gm", "[{0}] notice escopo={1} alvo='{2}' ({3})", user.Slot, b, text, flag ? "entregue" : "sin destinatário");
	}

	private static void Op_GmSetVars(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.CanExecuteGm(GmPermission.VariablesWrite))
		{
			user.Disconnect(199);
			return;
		}
		int num = (ctx.P.CanRead(2) ? ctx.P.UInt16() : 0);
		byte b = 0;
		for (int i = 0; i < num; i++)
		{
			if (!ctx.P.CanRead(8))
			{
				break;
			}
			uint num2 = (uint)ctx.P.Int32();
			uint num3 = (uint)ctx.P.Int32();
			if (num2 < 512)
			{
				ctx.World.GmVars[num2] = num3;
			}
			else
			{
				b++;
			}
		}
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(8).WriteByte(b);
		user.SendLobby(packetWriter.ToArray());
		Log.Info("gm", "[{0}] set {1} vars ({2} falhas)", user.Slot, num, b);
	}

	private static void Op_GmQueryEntry(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (user.Status != 5 || !user.CanExecuteGm(GmPermission.QueryEntry))
		{
			user.Disconnect(17);
			return;
		}
		if (!GmFieldEntryRequest.TryParse(ctx.Raw, out var request))
		{
			user.Disconnect(17);
			return;
		}
		GmFieldEntrySnapshot snapshot = ctx.World.QueryGmFieldEntry(request.FieldId);
		user.SendLobby(GmFieldEntryFrames.Response(snapshot));
		Log.Debug("gm", "[{0}] query field {1}: status={2}", user.Slot, request.FieldId, snapshot.Status);
	}

	private static void Op_GmGetVars(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.CanExecuteGm(GmPermission.VariablesRead))
		{
			user.Disconnect(200);
			return;
		}
		int num = (ctx.P.CanRead(2) ? ctx.P.UInt16() : 0);
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(10);
		for (int i = 0; i < num; i++)
		{
			if (!ctx.P.CanRead(4))
			{
				break;
			}
			uint num2 = (uint)ctx.P.Int32();
			packetWriter.WriteUInt32((num2 < 512) ? ctx.World.GmVars[num2] : 0u);
		}
		user.SendLobby(packetWriter.ToArray());
	}

	private static void Op_GmSetClientMd5(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.CanExecuteGm(GmPermission.ClientHashWrite))
		{
			user.Disconnect(16);
			return;
		}
		string text = ctx.P.CString();
		string text2 = ctx.P.CString();
		if (!ClientHashPolicy.IsMd5(text) || !ClientHashPolicy.IsMd5(text2))
		{
			user.Disconnect(16);
			return;
		}
		ctx.World.Config.UpdateClientHashes(text, text2);
		Log.Info("gm", "[{0}] actualizó los hashes MD5 del cliente", user.Slot);
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(11).WriteByte(0).WriteCString(text)
			.WriteCString(text2);
		user.SendLobby(packetWriter.ToArray());
	}

	private static void Op_GmOperationIpGate(HandlerContext ctx)
	{
		byte? b = GmOperationPolicy.DisconnectReason(ctx.User.SubStatus, ctx.User.RemoteIp, ctx.World.Config.GmOperationAllowedIps);
		if (b.HasValue)
		{
			Log.Warn("gm", "[{0}] operación GM rechazada: substatus={1:X2}, ip={2}, disc={3:X2}", ctx.User.Slot, ctx.User.SubStatus, ctx.User.RemoteIp, b.Value);
			ctx.User.Disconnect(b.Value);
		}
	}

	private static void Op_KeepAlive(HandlerContext context)
	{
		long num = context.User.RecordKeepAlive();
		if (KeepAliveRules.IsLate(num))
		{
			Log.Warn("net", "[{0}] keepalive atrasado: {1}s", context.User.Slot, num / 1000);
		}
	}

	private static void Op_GameGuardAuth(HandlerContext ctx)
	{
		Log.Debug("ac", "[{0}] GameGuard report ({1} bytes) — aceito (GG desligado)", ctx.User.Slot, ctx.Raw.Length);
	}

	private static void Op_CharacterCreate(HandlerContext context)
	{
		context.User.BeginCharacterCreate(context.Raw);
	}

	private static void Op_CharacterDelete(HandlerContext context)
	{
		context.User.BeginCharacterDelete(context.Raw);
	}

	private static void Op_CharacterSelect(HandlerContext context)
	{
		context.User.BeginCharacterSelect(context.Raw);
	}

	private static void Op_CharacterChangeBuddyName(HandlerContext context)
	{
		context.User.BeginBuddyNameChange(context.Raw);
	}

	private static void Op_CharacterTutorialClear(HandlerContext context)
	{
		context.User.BeginCharacterTutorialClear(context.Raw);
	}

	private static void Op_CharacterStateClear(HandlerContext context)
	{
		context.User.BeginCharacterStateClear(context.Raw);
	}

	private static void Op_CharacterChangeCharName(HandlerContext context)
	{
		context.User.BeginCharacterRename(context.Raw);
	}

	private static void Op_ChristmasKill925(HandlerContext context)
	{
		if (AcceptsEventShop(context) && context.User.Status == 3 && ChristmasKillReport.TryParse(context.Raw, out var report))
		{
			context.User.BeginChristmasKill925(report);
		}
	}

	private static void Op_ChristmasBoxClaim925(HandlerContext context)
	{
		if (AcceptsEventShop(context) && context.User.Status == 3)
		{
			context.User.BeginChristmasBoxClaim925();
		}
	}

	private static void Op_Clan925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.BeginClan925(context.Opcode, context.Raw);
		}
	}

	private static void Op_ClassChange925(HandlerContext context)
	{
		if (!context.User.Authenticated || !context.User.SlotActive)
		{
			context.User.Disconnect(2);
		}
		else
		{
			context.User.BeginClassChange925(context.Raw);
		}
	}

	private static void Op_Compose925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.BeginCompose925(context.Raw);
		}
	}

	private static void Op_ComposeRemove925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.BeginComposeRemove925(context.Raw);
		}
	}

	private static void Op_Extract925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.BeginExtract925(context.Raw);
		}
	}

	private static void Op_Socket925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.BeginSocket925(context.Raw);
		}
	}

	private static void Op_GachaDraw925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.BeginGachaDraw925(context.Raw);
		}
	}

	private static void Op_GachaPreview925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.BeginGachaPreview925(context.Raw);
		}
	}

	private static bool Accepts925Session(HandlerContext context)
	{
		if (!context.User.Authenticated || !context.User.SlotActive)
		{
			context.User.Disconnect(2);
			return false;
		}
		return true;
	}

	public static void Dispatch(HandlerContext ctx)
	{
		if (Table.TryGetValue(ctx.Opcode, out var value))
		{
			Log.Debug("op", "[{0}] 0x{1:x2} {2}", ctx.User.Slot, ctx.Opcode, value.Name);
			try
			{
				value.Fn(ctx);
				return;
			}
			catch (Exception ex)
			{
				Log.Error("op", "[{0}] 0x{1:x2} {2}: {3}", ctx.User.Slot, ctx.Opcode, value.Name, ex.Message);
				return;
			}
		}
		int num = Math.Min(ctx.Raw.Length, 24);
		string text = ((num > 0) ? Convert.ToHexString(ctx.Raw.AsSpan(0, num)) : "<vacío>");
		if (PacketTrace.LenientUnknownOpcodes)
		{
			string text2 = ((ctx.Raw.Length != 0) ? Convert.ToHexString(ctx.Raw) : "<vacío>");
			Log.Warn("op", "[{0}] opcode 0x{1:x2} sin handler v925 ({2} B) -> ignorado (diagnóstico). hex={3}", ctx.User.Slot, ctx.Opcode, ctx.Raw.Length, text2);
		}
		else
		{
			Log.Warn("op", "[{0}] opcode 0x{1:x2} desconocido ({2} B, inicio={3}{4}) -> DISC {5}", ctx.User.Slot, ctx.Opcode, ctx.Raw.Length, text, (ctx.Raw.Length > num) ? "…" : "", (byte)201);
			ctx.User.Disconnect(201);
		}
	}

	public static string OpName(ushort op)
	{
		if (!Table.TryGetValue(op, out var value))
		{
			return $"op0x{op:x2}";
		}
		return value.Name;
	}

	public static bool AcceptsOpcode(ushort opcode)
	{
		return Table.ContainsKey(opcode);
	}

	public static bool UsesStub(ushort opcode)
	{
		Entry value;
		bool flag = Table.TryGetValue(opcode, out value);
		if (flag)
		{
			string name = value.Fn.Method.Name;
			bool flag2 = ((name == "Stub" || name == "ReconStub") ? true : false);
			flag = flag2;
		}
		return flag;
	}

	internal static byte[] Prefix(ushort subtype, byte[] body)
	{
		byte[] array = new byte[2 + body.Length];
		array[0] = (byte)(subtype & 0xFFu);
		array[1] = (byte)(subtype >> 8);
		Array.Copy(body, 0, array, 2, body.Length);
		return array;
	}

	private static Dictionary<ushort, Entry> Build()
	{
		return new Dictionary<ushort, Entry>
		{
			[1] = new Entry("EnterChannel", 4320768u, Op_EnterChannel),
			[2] = new Entry("RequestWorldInfo", 4321024u, Op_RequestWorldInfo),
			[3] = new Entry("GmServerOpenClose", 4321376u, Op_GmServerOpenClose),
			[4] = new Entry("AdminBan", 4321696u, Op_AdminBanEcho),
			[5] = new Entry("AdminNotice", 4321936u, Op_AdminNotice),
			[8] = new Entry("GmSetVars", 4362288u, Op_GmSetVars),
			[9] = new Entry("GmQueryEntry", 4322752u, Op_GmQueryEntry),
			[10] = new Entry("GmGetVars", 4362560u, Op_GmGetVars),
			[11] = new Entry("GmSetClientMd5", 4322432u, Op_GmSetClientMd5),
			[14] = new Entry("SuccessUdp", 4323904u, Op_SuccessUdp),
			[15] = new Entry("KeepAlive", 4324144u, Op_KeepAlive),
			[16] = new Entry("GameGuardAuth", 4324352u, Op_GameGuardAuth),
			[18] = new Entry("CharacterCreate", 4324560u, Op_CharacterCreate),
			[19] = new Entry("CharacterDelete", 4324880u, Op_CharacterDelete),
			[20] = new Entry("CharacterSelect", 4325104u, Op_CharacterSelect),
			[21] = new Entry("CharacterChangeBuddyName", 4325664u, Op_CharacterChangeBuddyName),
			[22] = new Entry("CharacterWhisper", 4325888u, Op_FieldWhisper),
			[23] = new Entry("CharacterWhereAmI", 4326416u, Op_GetLocation),
			[24] = new Entry("CharacterWhereAreYou", 4326688u, Op_FindUser),
			[25] = new Entry("CharacterGetUserName", 4327264u, Op_CharacterGetUserName),
			[26] = new Entry("CharacterTutorialClear", 4327488u, Op_CharacterTutorialClear),
			[27] = new Entry("CharacterStateClear", 4327648u, Op_CharacterStateClear),
			[28] = new Entry("CharacterChangeCharName", 4328000u, Op_CharacterChangeCharName),
			[30] = new Entry("ChannelCharacters", 4362800u, Op_ChannelCharacters),
			[32] = new Entry("SessionCleanup", 4307984u, Op_SessionCleanup),
			[34] = new Entry("ChannelChat", 4308128u, Op_ChannelChat),
			[41] = new Entry("ChannelFieldPingRequest", 4328480u, Op_ChannelFieldPingRequest),
			[42] = new Entry("ChannelFieldPingResponse", 4328624u, Op_ChannelFieldPingResponse),
			[44] = new Entry("InventoryEnter", 4328928u, Op_InventoryEnter),
			[45] = new Entry("InventoryLeave", 4329232u, Op_InventoryLeave),
			[46] = new Entry("InventoryBuy", 4330000u, Op_InventoryBuy),
			[47] = new Entry("InventorySell", 4330912u, Op_InventorySell),
			[49] = new Entry("InventoryMove", 4331632u, Op_InventoryMove),
			[50] = new Entry("InventoryBuyBag", 4335280u, Op_InventoryBuyBag),
			[51] = new Entry("InventoryAllocationPoint", 4336112u, Op_InventoryAllocationPoint),
			[52] = new Entry("InventoryBuyPowerUser", 4336400u, Op_InventoryBuyPowerUser),
			[53] = new Entry("InventoryBuyCharacterSlot", 4335696u, Op_InventoryBuyCharacterSlot),
			[54] = new Entry("FieldList", 4336784u, Op_FieldList),
			[56] = new Entry("FieldEnter", 4337920u, Op_FieldEnter),
			[57] = new Entry("FieldQuickEnter", 4338432u, Op_FieldQuickEnter),
			[58] = new Entry("FieldExit", 4338912u, Op_FieldExit),
			[59] = new Entry("FieldCreate", 4339072u, Op_FieldCreate),
			[61] = new Entry("FieldWeaponChange", 4340432u, Op_0x3D_Recon),
			[62] = new Entry("FieldChangeTeam", 4340592u, Op_0x3E_Recon),
			[63] = new Entry("FieldClose", 4340736u, Op_0x3F_Recon),
			[64] = new Entry("FieldKick", 4340928u, Op_0x40_Recon),
			[65] = new Entry("FieldChangeRule", 4341200u, Op_0x41_Recon),
			[66] = new Entry("FieldChangeSlotStatus", 4342016u, Op_0x42_Recon),
			[67] = new Entry("FieldGameStart", 4342288u, Op_0x43_Recon),
			[69] = new Entry("FieldGameEnter", 4342464u, Op_0x45_Recon),
			[70] = new Entry("FieldGameExit", 4342608u, Op_0x46_Recon),
			[71] = new Entry("FieldChat", 4343024u, Op_FieldChat),
			[72] = new Entry("FieldGameRoundStart", 4343360u, Op_FieldGameRoundStart),
			[164] = new Entry("FieldGameRoundStartPk", 4344976u, Op_FieldGameRoundStartPk),
			[74] = new Entry("FieldGameRoundEnd", 4343520u, Op_0x4A_Recon),
			[75] = new Entry("FieldGameAddPlayer", 4343728u, Op_0x4B_Recon),
			[76] = new Entry("FieldGameAddPlayerReply", 4343936u, Op_0x4C_Recon),
			[77] = new Entry("FieldGameMasterGolem", 4344192u, Op_0x4D_Recon),
			[79] = new Entry("FieldGameDiePlayer", 4344352u, Op_0x4F_Recon),
			[80] = new Entry("Op_0x50_Recon", 4344672u, Op_0x50_Recon),
			[83] = new Entry("FieldGameStagePoint", 4345872u, Op_FieldGameStagePoint),
			[97] = new Entry("WorldEchoReply", 4309616u, Op_WorldEchoReply),
			[86] = new Entry("FieldGameTunnelingAll", 4347424u, Op_FieldGameTunnelingAll),
			[87] = new Entry("FieldGameTunnelingOne", 4347600u, Op_FieldGameTunnelingOne),
			[89] = new Entry("FieldPingRequest", 4347824u, Op_FieldPingRequest),
			[90] = new Entry("FieldPingResponse", 4348000u, Op_FieldPingResponse),
			[91] = new Entry("FieldForceChangeTeam", 4348304u, Op_FieldForceChangeTeam),
			[93] = new Entry("FieldGameVoteOpen", 4348528u, Op_FieldVoteOpen),
			[94] = new Entry("FieldGameVote", 4348848u, Op_FieldVoteCast),
			[96] = new Entry("FieldBossTargetReport", 4349120u, Op_FieldBossTargetReport),
			[98] = new Entry("FieldSlotUdp", 4309680u, Op_FieldRelayAction),
			[100] = new Entry("GmOperation", 4359072u, Op_GmOperationIpGate),
			[101] = new Entry("ChCode", 4359216u, Op_VerifyClientHash),
			[107] = new Entry("PresentPeek", 4359840u, Op_PresentPeek),
			[108] = new Entry("PresentAccept", 4360016u, Op_PresentAccept),
			[109] = new Entry("PresentDispose", 4360720u, Op_PresentDispose),
			[110] = new Entry("FieldGamePotion", 4361360u, Op_FieldUseItem),
			[111] = new Entry("InventoryBuyPotionSlot", 4361600u, Op_InventoryBuyPotionSlot),
			[112] = new Entry("InventoryBuyStageRankClear", 4362928u, Op_InventoryBuyStageRankClear),
			[113] = new Entry("InventoryBuyStageLevelFree", 4363248u, Op_InventoryBuyStageLevelFree),
			[114] = new Entry("FieldInvitation", 4359456u, Op_FieldInvitation),
			[115] = new Entry("InventoryStackPotion", 4332112u, Op_InventoryStackPotion),
			[116] = new Entry("EnchantReinforce", 4333072u, Op_EnchantPreview),
			[117] = new Entry("BuyLotto", 4334240u, Op_BuyLotto),
			[118] = new Entry("AskLotto", 4335056u, Op_AskLotto),
			[119] = new Entry("ServerInfoDump", 4308576u, Op_ServerInfoDump),
			[120] = new Entry("ClanMembersQuery", 4308448u, Op_ClanMembersQuery),
			[121] = new Entry("DisconnectNotText", 4334192u, Op_DisconnectNotText),
			[136] = new Entry("Client925FileReport", 0u, Op_Client925FileReport),
			[167] = new Entry("Client925LargeReport", 0u, Op_Client925LargeReport),
			[155] = new Entry("PostStamp925", 4606464u, Op_PostStamp925),
			[156] = new Entry("PresentDetail925", 4609616u, Op_PresentDetail925),
			[179] = new Entry("PresentPage", 4609296u, Op_PresentPage),
			[180] = new Entry("PresentAccept925", 4609920u, Op_PresentAccept925),
			[181] = new Entry("PresentReject925", 4609728u, Op_PresentReject925),
			[189] = new Entry("ClassChange925", 4611712u, Op_ClassChange925),
			[190] = new Entry("ItemChange925", 4611920u, Op_ItemChange925),
			[214] = new Entry("ItemUse925", 0u, Op_ItemUse925),
			[215] = new Entry("LimitedSaleList925", 4614160u, Op_LimitedSaleList925),
			[217] = new Entry("LimitedSaleRecount925", 4614288u, Op_LimitedSaleRecount925),
			[220] = new Entry("QuestInfo925", 4614432u, Op_QuestInfo925),
			[222] = new Entry("QuestAbandon925", 4614528u, Op_QuestAbandon925),
			[224] = new Entry("QuestReward925", 4614640u, Op_QuestReward925),
			[233] = new Entry("Megaphone925", 4614736u, Op_Megaphone925),
			[150] = new Entry("StatBuffUse925", 4597648u, Op_StatBuffUse925),
			[188] = new Entry("PuStatUse925", 4611520u, Op_PuStatUse925),
			[329] = new Entry("PostMarkRemove925", 4620288u, Op_PostMarkRemove925),
			[160] = new Entry("LadderList925", 4607552u, Op_LadderList925),
			[183] = new Entry("LadderSearch925", 4610576u, Op_LadderSearch925),
			[184] = new Entry("LadderCancel925", 4610800u, Op_LadderCancel925),
			[185] = new Entry("AdventurerPackage925", 4610960u, Op_AdventurerPackage925),
			[197] = new Entry("PostPackage925", 4612368u, Op_PostPackage925),
			[171] = new Entry("PartCapsule925", 0u, Op_PartCapsule925),
			[203] = new Entry("RandomCube925", 0u, Op_RandomCube925),
			[300] = new Entry("Dye925", 0u, Op_Dye925),
			[302] = new Entry("InventorySplitPotion", 4618736u, Op_InventorySplitPotion),
			[178] = new Entry("InventoryArrange925", 4609168u, Op_InventoryArrange925),
			[289] = new Entry("ParsHammer925", 4618112u, Op_ParsHammer925),
			[285] = new Entry("Compose925", 4617840u, Op_Compose925),
			[307] = new Entry("AchievementList925", 4618992u, Op_AchievementList925),
			[311] = new Entry("AchievementTitle925", 4619088u, Op_AchievementTitle925),
			[286] = new Entry("PlayerDetail925", 4617968u, Op_PlayerDetail925),
			[324] = new Entry("MasterApprentice925", 4619952u, Op_MasterApprentice925),
			[330] = new Entry("ComposeRemove925", 4620400u, Op_ComposeRemove925),
			[337] = new Entry("Extract925", 4620832u, Op_Extract925),
			[187] = new Entry("Socket925", 4611216u, Op_Socket925),
			[208] = new Entry("Dissolve925", 4613376u, Op_Dissolve925),
			[209] = new Entry("RandomRoll925", 4613504u, Op_RandomRoll925),
			[210] = new Entry("RandomReset925", 4613632u, Op_RandomReset925),
			[211] = new Entry("RandomDecide925", 4613744u, Op_RandomDecide925),
			[318] = new Entry("Decompose925", 4619312u, Op_Decompose925),
			[317] = new Entry("Develop925", 4619200u, Op_Develop925),
			[204] = new Entry("GradeUp925", 4612688u, Op_GradeUp925),
			[205] = new Entry("PlayerInfo925", 4613184u, Op_PlayerInfo925),
			[334] = new Entry("GachaDraw925", 5326144u, Op_GachaDraw925),
			[137] = new Entry("EventShopBuy925", 4593424u, Op_EventShopBuy925),
			[294] = new Entry("ClanShopBuy925", 4618240u, Op_ClanShopBuy925),
			[346] = new Entry("EventShopCounter925", 4621264u, Op_EventShopCounter925),
			[240] = new Entry("LoginRewardClaim925", 4615280u, Op_LoginRewardClaim925),
			[123] = new Entry("LetterPickup925", 4604432u, Op_LetterPickup925),
			[130] = new Entry("ReferrerRegister925", 4605984u, Op_ReferrerRegister925),
			[245] = new Entry("CashRanking925", 4615632u, Op_CashRanking925),
			[246] = new Entry("CashWinners925", 4615728u, Op_CashWinners925),
			[355] = new Entry("PremiumPack925", 4621632u, Op_PremiumPack925),
			[133] = new Entry("PowerPackBuy925", 4638816u, Op_PowerPackBuy925),
			[343] = new Entry("StageBossKill925", 4620976u, Op_StageBossKill925),
			[344] = new Entry("StageDropClaim925", 4621152u, Op_StageDropClaim925),
			[237] = new Entry("ChristmasKill925", 4614896u, Op_ChristmasKill925),
			[238] = new Entry("ChristmasBoxClaim925", 4615104u, Op_ChristmasBoxClaim925),
			[251] = new Entry("ClanPage925", 4615824u, Op_Clan925),
			[252] = new Entry("ClanPageClose925", 4615920u, Op_Clan925),
			[253] = new Entry("ClanNameCheck925", 4616016u, Op_Clan925),
			[254] = new Entry("ClanCreate925", 4616160u, Op_Clan925),
			[258] = new Entry("ClanLeave925", 4616304u, Op_Clan925),
			[259] = new Entry("ClanKick925", 4616400u, Op_Clan925),
			[260] = new Entry("ClanGrade925", 4616544u, Op_Clan925),
			[261] = new Entry("ClanRequests925", 4616688u, Op_Clan925),
			[262] = new Entry("ClanDecide925", 4616784u, Op_Clan925),
			[263] = new Entry("ClanNotice925", 4616928u, Op_Clan925),
			[264] = new Entry("ClanIntro925", 4617056u, Op_Clan925),
			[265] = new Entry("ClanRanking925", 4617184u, Op_Clan925),
			[266] = new Entry("ClanSearch925", 4617296u, Op_Clan925),
			[267] = new Entry("ClanApply925", 4617440u, Op_Clan925),
			[268] = new Entry("ClanRename925", 4617584u, Op_Clan925),
			[269] = new Entry("ClanEmblem925", 4617728u, Op_Clan925),
			[335] = new Entry("GachaPreview925", 0u, Op_GachaPreview925)
		};
	}

	private static void Op_EnterChannel(HandlerContext ctx)
	{
		ClientSession u = ctx.User;
		int num = ctx.World.Groups.FindIndex((WorldGroup group) => group.Id == u.GroupId);
		if (num < 0)
		{
			Log.Warn("lobby", "[{0}] canal {1} inexistente -> DISC 7", u.Slot, u.GroupId);
			u.Disconnect(7);
			return;
		}
		u.Status = GmAuthorization.LobbyStatus(u.Authority, ctx.World.Config.GmEnabled, ctx.World.Groups[num].Special);
		Log.Info("lobby", "[{0}] entró al canal {1} (status={2})", u.Slot, u.GroupId, u.Status);
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(1).WriteByte(0);
		u.SendLobby(packetWriter.ToArray());
	}

	private static void Op_RequestWorldInfo(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (user.Status < 4)
		{
			user.Disconnect(8);
			return;
		}
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(2);
		packetWriter.WriteByte(ctx.World.Locked ? 1 : 0);
		packetWriter.WriteWord(0).WriteWord(ctx.World.Groups.Count);
		packetWriter.WriteInt32(0).WriteInt32(0);
		packetWriter.WriteCString(user.CharName);
		packetWriter.WriteCString(user.UserId);
		packetWriter.WriteBytes(new byte[20]);
		user.SendLobby(packetWriter.ToArray());
		Log.Info("lobby", "[{0}] world info enviado", user.Slot);
	}

	private static void Op_GmServerOpenClose(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.CanExecuteGm(GmPermission.ServerLock))
		{
			user.Disconnect(9);
			return;
		}
		byte b = (byte)(ctx.P.CanRead(1) ? ctx.P.Byte() : 0);
		if (b == 0)
		{
			if (ctx.World.Locked)
			{
				ctx.World.SetLocked(locked: false);
				Log.Info("gm", "[{0}] Server Open", user.Slot);
			}
		}
		else if (!ctx.World.Locked)
		{
			ctx.World.SetLocked(locked: true);
			Log.Info("gm", "[{0}] Server Close — desconectando no-GM", user.Slot);
			ctx.World.DisconnectNonGm(10);
		}
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(3).WriteByte(b);
		user.SendLobby(packetWriter.ToArray());
	}

	private static void Op_CashRanking925(HandlerContext context)
	{
		if (AcceptsEventShop(context))
		{
			context.User.BeginCashRanking925();
		}
	}

	private static void Op_CashWinners925(HandlerContext context)
	{
		if (AcceptsEventShop(context))
		{
			context.User.BeginCashWinners925();
		}
	}

	private static void Op_PremiumPack925(HandlerContext context)
	{
		if (AcceptsEventShop(context))
		{
			context.User.BeginPremiumPack925(context.Raw);
		}
	}

	private static void Op_EventShopBuy925(HandlerContext context)
	{
		if (AcceptsEventShop(context))
		{
			context.User.BeginEventShopBuy925(context.Raw);
		}
	}

	private static void Op_ClanShopBuy925(HandlerContext context)
	{
		if (AcceptsEventShop(context))
		{
			context.User.BeginClanShopBuy925(context.Raw);
		}
	}

	private static void Op_EventShopCounter925(HandlerContext context)
	{
		if (AcceptsEventShop(context))
		{
			context.User.BeginEventShopCounter925(context.Raw);
		}
	}

	private static void Op_LoginRewardClaim925(HandlerContext context)
	{
		if (AcceptsEventShop(context))
		{
			context.User.BeginLoginRewardClaim925();
		}
	}

	private static bool AcceptsEventShop(HandlerContext context)
	{
		if (!context.User.Authenticated || !context.User.SlotActive)
		{
			context.User.Disconnect(2);
			return false;
		}
		return true;
	}

	private static void Op_ReferrerRegister925(HandlerContext context)
	{
		if (AcceptsEventShop(context))
		{
			context.User.BeginReferrerRegister925(context.Raw);
		}
	}

	private static void Op_ChannelChat(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (user.Status != 2)
		{
			return;
		}
		string moderated = ctx.P.CString(4096);
		int num = moderated.IndexOf(':');
		string command;
		string command2;
		string command3;
		string command4;
		if (num >= 0 && moderated.Length >= num + 2 + 9 && string.CompareOrdinal(moderated, num + 2, "/roominfo", 0, 9) == 0)
		{
			int num2 = ParseIntAt(moderated, num + 12);
			if (!ctx.World.TryGetRoomInfo(num2, out FieldRoomInfoSnapshot snapshot))
			{
				return;
			}
			bool flag = user.CanExecuteGm(GmPermission.VariablesRead);
			foreach (byte[] item in FieldRoomInfoFrames.Responses(snapshot, flag))
			{
				user.SendLobby(item);
			}
			Log.Debug("room", "[{0}] /roominfo {1} (staff={2})", user.Slot, num2, flag);
		}
		else if (IsObserverCommand(moderated))
		{
			ToggleGmObserver(ctx);
		}
		else if (TryExtractCommand(moderated, "/avanzar", out command))
		{
			user.AdvanceClassByGmAsync();
		}
		else if (TryExtractCommand(moderated, "/aviso", out command2))
		{
			HandleNoticeCommand(ctx, command2, "/aviso", asServer: false);
		}
		else if (TryExtractCommand(moderated, "/servidor", out command3))
		{
			HandleNoticeCommand(ctx, command3, "/servidor", asServer: true);
		}
		else if (TryExtractCommand(moderated, "/addbot", out command4))
		{
			HandleAddBotCommand(ctx, command4);
		}
		else if (!IsSlashCommand(moderated, user) && ctx.World.ModerateChat(user, null, ChatScope.Channel, moderated, out moderated))
		{
			ctx.World.BroadcastChannelChat(user, moderated);
		}
	}

	private static void HandleNoticeCommand(HandlerContext ctx, string command, string name, bool asServer)
	{
		ClientSession user = ctx.User;
		if (user.Authority < (asServer ? 3 : 2))
		{
			ctx.World.MuteForUnauthorizedNotice(user);
			return;
		}
		int length = name.Length;
		string text = command.Substring(length, command.Length - length).Trim();
		if (text.Length == 0)
		{
			Log.Info("gm", "[{0}] {1} sin texto de '{2}'", user.Slot, name, user.CharName);
			return;
		}
		string text2 = (asServer ? "RiXGames" : user.CharName);
		int num = ctx.World.BroadcastNotice(text, text2, popup: true);
		Log.Info("gm", "[{0}] {1} de '{2}' firmado '{3}' a {4} jugador(es): {5}", user.Slot, name, user.CharName, text2, num, text);
	}

	private static void HandleAddBotCommand(HandlerContext ctx, string command)
	{
		ClientSession user = ctx.User;
		Field field = ctx.World.GetField(user.FieldId);
		if (field == null)
		{
			ctx.World.WhisperSystem(user, "voce no esta en una sala");
			return;
		}
		string[] array = command.Split(' ', StringSplitOptions.RemoveEmptyEntries);
		BotDifficulty difficulty = BotDifficulty.Normal;
		int count = 1;
		string[] subArray = array[1..];
		foreach (string text in subArray)
		{
			switch (text.ToLowerInvariant())
			{
			case "facil":
			case "fácil":
			case "easy":
				difficulty = BotDifficulty.Easy;
				continue;
			case "normal":
				difficulty = BotDifficulty.Normal;
				continue;
			case "hard":
			case "dificil":
			case "difícil":
				difficulty = BotDifficulty.Hard;
				continue;
			}
			if (int.TryParse(text, out var result))
			{
				count = Math.Clamp(result, 1, 10);
			}
		}
		ctx.World.AddNativeBotsAsync(field, user, difficulty, count);
	}

	private static void Op_FieldChat(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(126);
			return;
		}
		string moderated = ctx.P.CString(129);
		string command;
		string command2;
		string command3;
		if (GameText.ByteCount(moderated) >= 129)
		{
			user.Disconnect(128);
		}
		else if (IsObserverCommand(moderated))
		{
			ToggleGmObserver(ctx);
		}
		else if (TryExtractCommand(moderated, "/aviso", out command))
		{
			HandleNoticeCommand(ctx, command, "/aviso", asServer: false);
		}
		else if (TryExtractCommand(moderated, "/servidor", out command2))
		{
			HandleNoticeCommand(ctx, command2, "/servidor", asServer: true);
		}
		else if (TryExtractCommand(moderated, "/addbot", out command3))
		{
			HandleAddBotCommand(ctx, command3);
		}
		else
		{
			if (IsSlashCommand(moderated, user))
			{
				return;
			}
			byte status = user.Status;
			if ((uint)(status - 2) > 1u)
			{
				user.Disconnect(127);
				return;
			}
			Field field = ctx.World.GetField(user.FieldId);
			if (field != null)
			{
				PlayerRec playerRec = field.FindRec(user);
				if (playerRec != null && ctx.World.ModerateChat(user, null, ChatScope.Field, moderated, out moderated))
				{
					field.BroadcastField(71, FieldChatFrames.Message((byte)playerRec.Slot, moderated));
					Log.Debug("chat", "[{0}] field {1} seat {2}: {3}", user.Slot, field.Id, playerRec.Slot, moderated);
				}
			}
		}
	}

	private static void ToggleGmObserver(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (user.IsGm)
		{
			user.GmObserverMode = !user.GmObserverMode;
			ctx.World.WhisperSystem(user, user.GmObserverMode ? "Observador Activado / Observer ON" : "Observador Desactivado / Observer OFF");
			Log.Info("gm", "[{0}] modo observador {1}", user.Slot, user.GmObserverMode ? "activado" : "desactivado");
		}
	}

	private static bool IsObserverCommand(string text)
	{
		if (!TryExtractCommand(text, "/observador", out string command) && !TryExtractCommand(text, "/observer", out command))
		{
			return TryExtractCommand(text, "/spectator", out command);
		}
		return true;
	}

	private static bool TryExtractCommand(string text, string name, out string command)
	{
		command = "";
		int num = text.IndexOf(':');
		int[] array = ((num < 0) ? new int[1] : new int[2]
		{
			0,
			num + 1
		});
		for (int i = 0; i < array.Length; i++)
		{
			int j;
			for (j = array[i]; j < text.Length && char.IsWhiteSpace(text[j]); j++)
			{
			}
			if (text.AsSpan(j).StartsWith(name, StringComparison.Ordinal))
			{
				int num2 = j + name.Length;
				if (num2 >= text.Length || char.IsWhiteSpace(text[num2]))
				{
					int num3 = j;
					command = text.Substring(num3, text.Length - num3);
					return true;
				}
			}
		}
		return false;
	}

	private static bool IsSlashCommand(string text, ClientSession sender)
	{
		if (text.TrimStart().StartsWith('/'))
		{
			return true;
		}
		int num = text.IndexOf(':');
		if (num < 0 || !string.Equals(text.Substring(0, num).Trim(), sender.CharName, StringComparison.Ordinal))
		{
			return false;
		}
		int num2 = num + 1;
		return text.Substring(num2, text.Length - num2).TrimStart().StartsWith('/');
	}

	private static int ParseIntAt(string s, int start)
	{
		if (start >= s.Length)
		{
			return -1;
		}
		int i;
		for (i = start; i < s.Length && (char.IsDigit(s[i]) || (i == start && s[i] == '-')); i++)
		{
		}
		if (!int.TryParse(s.AsSpan(start, i - start), out var result))
		{
			return -1;
		}
		return result;
	}

	private static CharacterPresenceSnapshot Presence(ClientSession session)
	{
		return new CharacterPresenceSnapshot(session.Status, session.GameInfoId, session.ActiveCharId, session.SubStatus, session.CharName, session.ChannelId, session.FieldId);
	}

	private static void Op_FieldWhisper(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!CharacterPresenceRules.HasSelectedCharacter(Presence(user)))
		{
			user.Disconnect(33);
			return;
		}
		string text = ctx.P.CString();
		if (GameText.ByteCount(text) >= 13)
		{
			user.Disconnect(34);
			return;
		}
		string moderated = ctx.P.CString();
		if (GameText.ByteCount(moderated) >= 129)
		{
			user.Disconnect(35);
			return;
		}
		ClientSession clientSession = CharacterPresenceRules.FindTarget(ctx.World.Sessions, text, Presence);
		if (clientSession != null && ctx.World.ModerateChat(user, clientSession, ChatScope.Whisper, moderated, out moderated))
		{
			byte[] payload = WhisperLocationProtocol.Whisper(user.CharName, moderated);
			clientSession.SendLobby(payload);
			user.SendLobby(payload);
		}
		else
		{
			user.SendLobby(WhisperLocationProtocol.WhisperNotFound());
		}
	}

	private static void Op_GetLocation(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		CharacterPresenceSnapshot presence = Presence(user);
		WorldLocation location;
		if (!CharacterPresenceRules.HasSelectedCharacter(presence))
		{
			user.Disconnect(36);
		}
		else if (!CharacterPresenceRules.TryGetLocation(presence, out location))
		{
			user.Disconnect(37);
		}
		else
		{
			user.SendLobby(WhisperLocationProtocol.WhereAmI((byte)ctx.World.Config.ServerId, location));
		}
	}

	private static void Op_FindUser(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!CharacterPresenceRules.HasSelectedCharacter(Presence(user)))
		{
			user.Disconnect(38);
			return;
		}
		string text = ctx.P.CString();
		if (GameText.ByteCount(text) >= 13)
		{
			user.Disconnect(39);
			return;
		}
		ClientSession clientSession = CharacterPresenceRules.FindTarget(ctx.World.Sessions, text, Presence);
		if (clientSession != null && CharacterPresenceRules.TryGetLocation(Presence(clientSession), out var location))
		{
			user.SendLobby(WhisperLocationProtocol.WhereAreYou(text, location));
		}
		else
		{
			user.SendLobby(WhisperLocationProtocol.WhereAreYouNotFound(text));
		}
	}

	private static void Op_PlayerInfo925(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (CharacterPresenceRules.HasSelectedCharacter(Presence(user)))
		{
			string text = ctx.P.CString();
			int length = text.Length;
			ClientSession clientSession = ((length > 0 && length < 13) ? CharacterPresenceRules.FindTarget(ctx.World.Sessions, text, Presence) : null);
			if (clientSession != null)
			{
				ctx.World.SendPlayerInfo925Async(user, clientSession);
			}
			else
			{
				user.SendEncryptedFrame(PlayerInfoFrames925.Failure(1));
			}
			Log.Info("lobby", "[{0}] ver info de '{1}' -> {2}", user.Slot, text, (clientSession != null) ? "ficha" : "no encontrado");
		}
	}

	private static void Op_CharacterGetUserName(HandlerContext context)
	{
		context.User.BeginCharacterIdentityLookup(context.Raw);
	}

	private static void Op_FieldGameTunnelingAll(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(161);
		}
		else
		{
			if (user.Status != 3)
			{
				return;
			}
			ushort num = ctx.P.UInt16();
			if (num > 1000)
			{
				user.Disconnect(162);
				return;
			}
			byte[] array = ctx.P.Bytes(num);
			array = AmyRoseEnhancer.Apply(user, array);
			Field field = ctx.World.GetField(user.FieldId);
			if (field == null)
			{
				return;
			}
			List<ClientSession> list = new List<ClientSession>();
			lock (field.SyncRoot)
			{
				PlayerRec playerRec = field.FindRec(user);
				if (((int?)playerRec?.State).GetValueOrDefault() != 4)
				{
					return;
				}
				PlayerRec[] slots = field.Slots;
				foreach (PlayerRec playerRec2 in slots)
				{
					if (playerRec2.Session != null && TunnelingRelayPolicy.ShouldRelayAll(field, playerRec, playerRec2))
					{
						list.Add(playerRec2.Session);
					}
				}
			}
			using PacketWriter packetWriter = new PacketWriter();
			packetWriter.WriteWord(num);
			packetWriter.WriteBytes(array);
			ClientSession.SendFieldMessageToMany(list, 87, packetWriter.ToArray());
			ctx.World.ObserveBot925Tunnel(user, array);
		}
	}

	private static void Op_FieldGameTunnelingOne(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(163);
		}
		else
		{
			if (user.Status != 3)
			{
				return;
			}
			byte b = ctx.P.Byte();
			if (b > 19)
			{
				user.Disconnect(164);
				return;
			}
			ushort num = ctx.P.UInt16();
			if (num > 1000)
			{
				user.Disconnect(165);
				return;
			}
			byte[] array = ctx.P.Bytes(num);
			array = AmyRoseEnhancer.Apply(user, array);
			Field field = ctx.World.GetField(user.FieldId);
			if (field == null)
			{
				return;
			}
			ClientSession session;
			lock (field.SyncRoot)
			{
				PlayerRec playerRec = field.FindRec(user);
				PlayerRec playerRec2 = field.RecAt(b);
				if (playerRec == null || playerRec2?.Session == null || !TunnelingRelayPolicy.ShouldRelayOne(field, playerRec, playerRec2))
				{
					return;
				}
				session = playerRec2.Session;
			}
			using PacketWriter packetWriter = new PacketWriter();
			packetWriter.WriteWord(num);
			packetWriter.WriteBytes(array);
			session.SendMessage(87, packetWriter.ToArray());
		}
	}

	private static void Op_FieldPingRequest(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(166);
		}
		else
		{
			if (user.Status != 3)
			{
				return;
			}
			byte b = ctx.P.Byte();
			if (b > 19)
			{
				user.Disconnect(167);
				return;
			}
			uint value = ctx.P.UInt32();
			Field field = ctx.World.GetField(user.FieldId);
			if (field == null)
			{
				return;
			}
			lock (field.SyncRoot)
			{
				PlayerRec playerRec = field.RecAt(b);
				PlayerRec playerRec2 = field.RecAt(field.MasterSlot);
				bool flag = playerRec == null;
				if (!flag)
				{
					byte state = playerRec.State;
					bool flag2 = ((state == 0 || state == 5) ? true : false);
					flag = flag2;
				}
				if (flag || playerRec2?.Session == null)
				{
					return;
				}
				using PacketWriter packetWriter = new PacketWriter();
				packetWriter.WriteWord(user.Slot);
				packetWriter.WriteUInt32(value);
				playerRec2.Session.SendMessage(89, packetWriter.ToArray());
			}
		}
	}

	private static void Op_FieldPingResponse(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(168);
		}
		else
		{
			if (user.Status != 3)
			{
				return;
			}
			ushort num = ctx.P.UInt16();
			if (num >= ctx.World.MaxUser)
			{
				user.Disconnect(169);
				return;
			}
			uint value = ctx.P.UInt32();
			Field field = ctx.World.GetField(user.FieldId);
			if (field == null)
			{
				return;
			}
			lock (field.SyncRoot)
			{
				PlayerRec playerRec = field.FindRec(user);
				ClientSession session = ctx.World.GetSession(num);
				if (playerRec == null || ((int?)session?.Status).GetValueOrDefault() != 3 || session.FieldId != user.FieldId)
				{
					return;
				}
				using PacketWriter packetWriter = new PacketWriter();
				packetWriter.WriteWord((ushort)playerRec.Slot);
				packetWriter.WriteUInt32(value);
				session.SendEncryptedFrame(Prefix(90, packetWriter.ToArray()));
			}
		}
	}

	private static void Op_FieldVoteOpen(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(173);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(174);
			return;
		}
		byte targetSeat = ctx.P.Byte();
		string reason = ctx.P.CString();
		Field field = ctx.World.GetField(user.FieldId);
		PlayerRec playerRec = field?.FindRec(user);
		if (field == null || playerRec == null)
		{
			return;
		}
		lock (field.SyncRoot)
		{
			FieldVoteTransition transition = field.ProcessVote(0, (byte)playerRec.Slot, targetSeat, reason, Environment.TickCount64);
			DeliverFieldVoteTransition(user, field, playerRec, transition);
		}
	}

	private static void Op_FieldVoteCast(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(175);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(176);
			return;
		}
		byte choice = ctx.P.Byte();
		Field field = ctx.World.GetField(user.FieldId);
		PlayerRec playerRec = field?.FindRec(user);
		if (field == null || playerRec == null)
		{
			return;
		}
		lock (field.SyncRoot)
		{
			FieldVoteTransition transition = field.ProcessVote(choice, (byte)playerRec.Slot, 0, null, Environment.TickCount64);
			DeliverFieldVoteTransition(user, field, playerRec, transition);
		}
	}

	private static void DeliverFieldVoteTransition(ClientSession requester, Field field, PlayerRec sender, FieldVoteTransition transition)
	{
		if (transition.Opened)
		{
			byte[] data = FieldVoteFrames.OpenBody(field.VoteTargetSeat, field.VoteReason);
			PlayerRec[] slots = field.Slots;
			foreach (PlayerRec playerRec in slots)
			{
				if (playerRec.Playing && playerRec.Session != null && playerRec != sender && playerRec.Slot != field.VoteTargetSeat)
				{
					playerRec.Session.SendMessage(93, data);
				}
			}
			Log.Info("vote", "field {0}: seat {1} abriu voto contra seat {2}, motivo='{3}'", field.Id, sender.Slot, field.VoteTargetSeat, field.VoteReason);
		}
		if (transition.Final != null)
		{
			byte[] data2 = FieldVoteFrames.ResultBody(transition.Final);
			field.BroadcastFieldPlaying(95, data2);
			Log.Info("vote", "field {0}: voto finalizado yes={1} no={2} abstain={3} penalidade={4}", field.Id, transition.Final.Yes, transition.Final.No, transition.Final.Abstain, transition.Final.PenaltyApplied);
		}
		if (transition.Status != 0)
		{
			requester.SendLobby(FieldVoteFrames.Status(transition.Status));
		}
	}

	private static void Op_FieldForceChangeTeam(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(170);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(171);
			return;
		}
		if (user.SubStatus != 1)
		{
			user.Disconnect(172);
			return;
		}
		Field field = ctx.World.GetField(user.FieldId);
		PlayerRec playerRec = field?.FindRec(user);
		if (field == null || playerRec == null || field.State == 2 || playerRec.Slot != field.MasterSlot)
		{
			return;
		}
		byte b = ctx.P.Byte();
		if (b < 18)
		{
			ClientSession clientSession = field.RecAt(b)?.Session;
			ForcedTeamChangeResult forcedTeamChangeResult;
			byte newSeat;
			lock (field.SyncRoot)
			{
				forcedTeamChangeResult = field.ForceChangeTeam(b, out newSeat);
			}
			switch (forcedTeamChangeResult)
			{
			case ForcedTeamChangeResult.Denied:
				clientSession?.SendMessage(62, FieldForceChangeTeamFrames.Denied());
				break;
			case ForcedTeamChangeResult.Changed:
				field.BroadcastField(62, FieldForceChangeTeamFrames.Changed(b, newSeat));
				Log.Ok("field", "[{0}] forzó time/seat {1}->{2} en el field {3}", user.Slot, b, newSeat, field.Id);
				break;
			}
		}
	}

	private static void Op_FieldBossTargetReport(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(177);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(178);
			return;
		}
		Field field = ctx.World.GetField(user.FieldId);
		if (field == null)
		{
			return;
		}
		PlayerRec playerRec = field.FindRec(user);
		if (playerRec == null)
		{
			return;
		}
		byte b = (byte)playerRec.Slot;
		lock (field.SyncRoot)
		{
			if (b == field.LeaderSlotA || b == field.LeaderSlotB)
			{
				byte targetGroup = ctx.P.Byte();
				ushort value = ctx.P.UInt16();
				field.ApplyBossTarget(b, targetGroup, value);
			}
		}
	}

	private static void Op_WorldEchoReply(HandlerContext ctx)
	{
		int num2 = (ctx.User.WorldEchoValue = ctx.P.Int32());
		if (num2 == ctx.World.EchoReference)
		{
			ctx.World.EchoMatchCount++;
		}
	}

	private static void Op_FieldRelayAction(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary || (user.Status != 2 && user.Status != 3) || !ctx.P.CanRead(1))
		{
			return;
		}
		byte b = ctx.P.Byte();
		Field field = ctx.World.GetField(user.FieldId);
		if (field != null && field.TryResolveSlotUdpRelay(user, b, out ClientSession target, out byte senderSeat))
		{
			byte[] data = PeerEndpointFrame925.Build(senderSeat, user.BuildRoomPlayerBlock925(0));
			target.SendMessage(98, data);
			if (target != user)
			{
				user.SendMessage(98, PeerEndpointFrame925.Build(b, target.BuildRoomPlayerBlock925(0)));
			}
			Log.Debug("field", "[{0}] 0x62 bootstrap UDP seat {1}->{2} no field {3}", user.Slot, senderSeat, b, field.Id);
		}
	}

	private static void Op_FieldUseItem(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(208);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(209);
			return;
		}
		byte b = ctx.P.Byte();
		short num = ctx.P.Int16();
		byte b2 = ctx.World.GetField(user.FieldId)?.Mode ?? 0;
		if (!user.AuthorizeFieldPotionUse(b, num, b2))
		{
			user.Disconnect(210);
			return;
		}
		Log.Info("potion", "[{0}] 0x6e autorizado: slot={1} item={2} mode={3}", user.Slot, b, num, b2);
		user.PersistFieldPotionUseAsync(b, num);
	}

	private static void Op_InventoryEnter(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (user.GameInfoId <= 0 || user.ActiveCharId <= 0)
		{
			user.Disconnect(50);
		}
		else if (user.Status != 2)
		{
			user.Disconnect(51);
		}
		else
		{
			user.HandleInventoryEnter();
		}
	}

	private static void Op_InventoryLeave(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (user.GameInfoId <= 0 || user.ActiveCharId <= 0)
		{
			user.Disconnect(52);
		}
		else if (user.Status != 2)
		{
			user.Disconnect(53);
		}
		else
		{
			user.HandleInventoryLeave();
		}
	}

	private static void Op_FieldInvitation(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(214);
			return;
		}
		byte status = user.Status;
		if ((uint)(status - 2) > 1u)
		{
			user.Disconnect(215);
			return;
		}
		ushort targetSlot = ctx.P.UInt16();
		ClientSession clientSession = ctx.World.Sessions.FirstOrDefault((ClientSession s) => s.Slot == targetSlot);
		if (clientSession == null || !clientSession.InField)
		{
			user.Disconnect(216);
			return;
		}
		Field field = ctx.World.GetField(user.FieldId);
		if (field == null)
		{
			user.Disconnect(214);
			return;
		}
		clientSession.SendLobby(FieldInvitationFrames.Notification(user.Slot, user.CharName ?? string.Empty, (ushort)field.Id, field));
		Log.Info("field", "[{0}] invitó sesión {1} para field {2}", user.Slot, targetSlot, field.Id);
	}

	private static void Op_EnchantPreview(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (Accepts925Session(ctx))
		{
			user.BeginEnchant925(ctx.Raw);
		}
	}

	private static void Op_BuyLotto(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(229);
		}
		else if (user.Status != 2)
		{
			user.Disconnect(230);
		}
		else
		{
			user.HandleLotteryPurchaseAsync(ctx.Raw);
		}
	}

	private static void Op_AskLotto(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(232);
		}
		else if (user.Status != 2)
		{
			user.Disconnect(233);
		}
		else
		{
			user.HandleLotteryPageAsync(ctx.Raw);
		}
	}

	private static void Op_InventoryAllocationPoint(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(67);
			return;
		}
		if (user.Status != 2)
		{
			user.Disconnect(68);
			return;
		}
		byte b = (byte)(ctx.P.CanRead(1) ? ctx.P.Byte() : 0);
		if (b > 9)
		{
			SendAllocationResult(user, 5);
			return;
		}
		int num = ((ctx.Raw.Length <= 1) ? 1 : ctx.Raw[1]);
		Log.Info("shop", "[{0}] 0x33 asignación stat={1} cantidad={2} ({3})", user.Slot, b, num, Convert.ToHexString(ctx.Raw));
		user.HandleStatAllocationAsync(b, num);
	}

	private static void SendAllocationResult(ClientSession user, byte status)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(51).WriteByte(status);
		user.SendLobby(packetWriter.ToArray());
	}

	private static void Op_VerifyClientHash(HandlerContext ctx)
	{
		string received = (ctx.P.CanRead(32) ? Encoding.ASCII.GetString(ctx.P.Bytes(32)) : string.Empty);
		byte? b = ClientHashPolicy.FieldDisconnectReason(ctx.User.VerifyMode, ctx.User.InField, received, ctx.World.Config.ClientHashes);
		if (b.HasValue)
		{
			Log.Warn("integrity", "[{0}] ChCode recusado (mode={1}, disc={2:X2})", ctx.User.Slot, ctx.User.VerifyMode, b.Value);
			ctx.User.Disconnect(b.Value);
		}
	}

	private static void Op_ServerInfoDump(HandlerContext ctx)
	{
		Log.Warn("protocol", "[{0}] ServerInfoDump 0x77 dormente ignorado", ctx.User.Slot);
	}

	private static void Op_ClanMembersQuery(HandlerContext ctx)
	{
		SendClanMembersAsync(ctx);
	}

	private static async Task SendClanMembersAsync(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		byte[] plaintext = await ctx.World.ClanMembersFrameAsync(user);
		if (user.Connected)
		{
			user.SendEncryptedFrame(plaintext);
		}
	}

	private static void Op_ItemChange925(HandlerContext context)
	{
		if (!context.User.Authenticated || !context.User.SlotActive)
		{
			context.User.Disconnect(2);
		}
		else
		{
			context.User.BeginItemChange925(context.Raw);
		}
	}

	private static void Op_LadderList925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			Log.Info("ladder", "[{0}] 0xA0 lista Ladder ({1})", context.User.Slot, Convert.ToHexString(context.Raw));
			context.User.SendEncryptedFrame(LadderFrames.EmptyList());
		}
	}

	private static void Op_LadderSearch925(HandlerContext context)
	{
		if (!Accepts925Session(context))
		{
			return;
		}
		if (!LadderFrames.TryParseSearch(context.Raw, out byte mode, out byte total, out byte[] extra))
		{
			context.User.SendEncryptedFrame(LadderFrames.SearchAck(0, 0, 2));
			return;
		}
		byte b = context.World.LadderSearch(context.User, mode, total, extra);
		Log.Info("ladder", "[{0}] 0xB7 modo={1} total={2} extra={3} -> {4}", context.User.Slot, mode, total, Convert.ToHexString(extra), b);
		context.User.SendEncryptedFrame(LadderFrames.SearchAck(mode, total, b));
		if (b == 0)
		{
			context.World.TryStartLadderMatch(total / 2);
		}
	}

	private static void Op_LadderCancel925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			LadderFrames.TryParseCancel(context.Raw, out var mode);
			bool flag = context.World.LadderCancel(context.User);
			Log.Info("ladder", "[{0}] 0xB8 modo={1} en cola={2}", context.User.Slot, mode, flag);
			context.User.SendEncryptedFrame(LadderFrames.CancelAck(mode, 0));
		}
	}

	private static void Op_LetterPickup925(HandlerContext context)
	{
		if (AcceptsEventShop(context) && context.User.Status == 3)
		{
			context.User.BeginLetterPickup925(context.Raw);
		}
	}

	private static void Op_LimitedSaleList925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.HandleLimitedSaleList925Async();
		}
	}

	private static void Op_LimitedSaleRecount925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.HandleLimitedSaleRecount925Async(context.Raw);
		}
	}

	private static void Op_PlayerDetail925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			if (LobbyInfoFrames925.TryParseDetailRequest(context.Raw, out string name))
			{
				context.World.SendPlayerDetail925Async(context.User, name);
			}
			else
			{
				context.User.SendEncryptedFrame(LobbyInfoFrames925.DetailFailed());
			}
		}
	}

	private static void Op_MasterApprentice925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.World.SendMasterApprentice925(context.User);
		}
	}

	private static void Op_Megaphone925(HandlerContext context)
	{
		if (!context.User.Authenticated || !context.User.SlotActive)
		{
			context.User.Disconnect(2);
		}
		else
		{
			context.User.BeginMegaphone925(context.Raw);
		}
	}

	private static void Op_ParsHammer925(HandlerContext context)
	{
		if (!context.User.Authenticated || !context.User.SlotActive)
		{
			context.User.Disconnect(2);
		}
		else
		{
			context.User.BeginParsHammer925(context.Raw);
		}
	}

	private static void Op_PostStamp925(HandlerContext context)
	{
		if (!context.User.Authenticated || !context.User.SlotActive)
		{
			context.User.Disconnect(2);
		}
		else
		{
			context.User.BeginPostStamp925(context.Raw);
		}
	}

	private static void Op_PowerPackBuy925(HandlerContext context)
	{
		if (AcceptsEventShop(context))
		{
			context.User.BeginPowerPackBuy925(context.Raw);
		}
	}

	private static void Op_QuestInfo925(HandlerContext context)
	{
		QuestSession(context)?.BeginQuestInfo925();
	}

	private static void Op_QuestAbandon925(HandlerContext context)
	{
		QuestSession(context)?.BeginQuestAbandon925();
	}

	private static void Op_QuestReward925(HandlerContext context)
	{
		QuestSession(context)?.BeginQuestReward925();
	}

	private static ClientSession? QuestSession(HandlerContext context)
	{
		if (!context.User.Authenticated || context.User.ActiveCharId <= 0)
		{
			Log.Warn("quest", "[{0}] petición de misión sin personaje activo", context.User.Slot);
			return null;
		}
		return context.User;
	}

	internal static Field? ReconField(HandlerContext ctx)
	{
		return ctx.World.GetField(ctx.User.FieldId);
	}

	internal static PlayerRec? ReconRec(HandlerContext ctx, out Field? field)
	{
		field = ctx.World.GetField(ctx.User.FieldId);
		return field?.FindRec(ctx.User);
	}

	internal static bool ReconGate(HandlerContext ctx, byte disc)
	{
		ClientSession user = ctx.User;
		if (user.InField && user.FieldSecondary && user.Status == 3)
		{
			return true;
		}
		if (disc != 0)
		{
			user.Disconnect(disc);
		}
		return false;
	}

	internal static void SendField(HandlerContext ctx, ushort msgType, byte[] body)
	{
		ctx.User.SendMessage(msgType, body);
	}

	internal static void SendLobbyMsg(HandlerContext ctx, ushort msgType, byte[] body)
	{
		ctx.User.SendEncryptedFrame(Prefix(msgType, body));
	}

	internal static void Op_0x43_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(119);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(120);
			return;
		}
		Field field;
		PlayerRec playerRec = ReconRec(ctx, out field);
		if (field == null || playerRec == null)
		{
			user.Disconnect(121);
			return;
		}
		if (playerRec.Slot != field.MasterSlot)
		{
			user.Disconnect(121);
			return;
		}
		Log.Info("combat", "[{0}] 0x43 engage (field {1} seat {2} host)", user.Slot, field.Id, playerRec.Slot);
		lock (field.SyncRoot)
		{
			Combat_0x43_Engage(ctx, field);
		}
	}

	private static void Combat_0x43_Engage(HandlerContext ctx, Field field)
	{
		if (field.State == 2 || field.State == 0)
		{
			return;
		}
		sbyte b = 0;
		PlayerRec playerRec = field.RecAt(field.MasterSlot);
		bool flag = playerRec != null && playerRec.State == 1;
		if (!flag)
		{
			switch (field.Mode)
			{
			case 1:
			case 3:
			case 4:
				b = (sbyte)((field.MinLevel != field.MaxLevel) ? 1 : 2);
				break;
			case 2:
				b = ((CountTeam(field, 0) + CountTeam(field, 1) <= 1) ? ((sbyte)1) : ((sbyte)0));
				break;
			default:
				b = 0;
				break;
			}
			if (b == 0 || b == 2)
			{
				bool flag2 = false;
				for (int i = 0; i < 18; i++)
				{
					if (i != field.MasterSlot)
					{
						byte b2 = field.RecAt(i)?.State ?? 0;
						if (b2 == 1 || b2 == 4 || b2 == 3)
						{
							flag2 = true;
							break;
						}
					}
				}
				if (!flag2)
				{
					flag = true;
				}
				else
				{
					b = 3;
				}
			}
		}
		if (flag)
		{
			field.ArmMatch(Environment.TickCount64);
			b = 0;
		}
		else if (b != 0)
		{
			ctx.User.SendMessage(67, new byte[1] { (byte)b });
			Log.Info("combat", "[{0}] 0x43 engage abortado (cause {1})", ctx.User.Slot, b);
			return;
		}
		field.BroadcastField(67, new byte[1]);
		ctx.World.Bots.PublishMatchSpawns(field);
		field.Phase = MatchPhase.Pre;
		field.DeadlineMs = Environment.TickCount64 + 40000;
		field.Warned30 = 0;
		Log.Ok("combat", "[{0}] 0x43 START broadcast (field {1}, fase=Pre, deadline +40s)", ctx.User.Slot, field.Id);
	}

	internal static void Op_0x45_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(122);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(123);
			return;
		}
		Field field;
		PlayerRec playerRec = ReconRec(ctx, out field);
		if (field != null && playerRec != null)
		{
			Log.Info("combat", "[{0}] 0x45 spawn (field {1} seat {2})", user.Slot, field.Id, playerRec.Slot);
			if (Combat_0x45_SpawnInto(field, playerRec.Slot, ctx.World.Config.ForceTunneling))
			{
				user.PlayerSpawnMatchId = field.MatchId;
				ctx.World.Bots.SendMatchSpawnsTo(user, field);
			}
		}
	}

	internal static bool Combat_0x45_SpawnInto(Field field, int seat, bool forceTunneling, ClientSession? except = null)
	{
		PlayerRec playerRec = field.RecAt(seat);
		if (playerRec == null)
		{
			return false;
		}
		sbyte b;
		if (field.State != 2)
		{
			b = 1;
		}
		else if (playerRec.Playing)
		{
			b = 0;
		}
		else if (playerRec.Observer)
		{
			if (playerRec.State != 4)
			{
				playerRec.State = 3;
			}
			b = 0;
		}
		else if (field.Mode == 2)
		{
			playerRec.State = 3;
			b = 0;
		}
		else
		{
			int num = 0;
			int num2 = 0;
			for (int i = 0; i < 10; i++)
			{
				PlayerRec playerRec2 = field.RecAt(i);
				if (playerRec2 != null && (playerRec2.State == 3 || playerRec2.State == 4) && !playerRec2.Dead && !playerRec2.Observer)
				{
					num++;
				}
			}
			for (int j = 10; j < 20; j++)
			{
				PlayerRec playerRec3 = field.RecAt(j);
				if (playerRec3 != null && (playerRec3.State == 3 || playerRec3.State == 4) && !playerRec3.Dead && !playerRec3.Observer)
				{
					num2++;
				}
			}
			bool flag = playerRec.State == 1;
			if (seat < 10)
			{
				if (!flag && num2 < num)
				{
					b = 2;
				}
				else
				{
					playerRec.State = 3;
					b = 0;
				}
			}
			else if (!flag && num < num2)
			{
				b = 2;
			}
			else
			{
				playerRec.State = 3;
				b = 0;
			}
		}
		if (b != 0)
		{
			playerRec.Session?.SendMessage(69, FieldLifecycleFrames.SpawnRejected((byte)seat, (byte)b));
			Log.Info("field", "spawn recusado (field {0} seat {1} result {2})", field.Id, seat, b);
			return false;
		}
		playerRec.Dead = false;
		playerRec.RoundScore = 0;
		field.BroadcastField(69, FieldLifecycleFrames.Spawn((byte)seat), except);
		PublishTunnelingPresenceOnSpawn(field, playerRec, forceTunneling);
		Log.Ok("field", "spawn OK (field {0} seat {1} team {2})", field.Id, seat, playerRec.Team);
		return true;
	}

	private static void PublishTunnelingPresenceOnSpawn(Field field, PlayerRec record, bool forceTunneling)
	{
		switch (field.RegisterTunnelingPresence((byte)record.Slot, record.Session != null && (forceTunneling || record.Session.UdpObservedEndpoint == null)))
		{
		case TunnelingPresenceChange.Enabled:
			field.BroadcastField(84, Array.Empty<byte>());
			break;
		case TunnelingPresenceChange.SyncEnabled:
			record.Session?.SendMessage(84, Array.Empty<byte>());
			break;
		}
	}

	internal static void Op_0x46_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(124);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(125);
			return;
		}
		Field field;
		PlayerRec playerRec = ReconRec(ctx, out field);
		if (field == null || playerRec == null)
		{
			return;
		}
		byte b = (ctx.P.CanRead(1) ? ctx.P.Byte() : byte.MaxValue);
		user.Status = 2;
		bool flag = false;
		lock (field.SyncRoot)
		{
			if (b < 2 && Combat_CanHit(field, playerRec.Slot))
			{
				int num = Combat_KillDiff(field, playerRec.Slot);
				int num2 = Combat_ApplyExitExperiencePenalty(user, (byte)num);
				ctx.World.Db.UpdateCharacterExperienceAsync(user.ActiveCharId, (uint)num2);
				user.SendMessage(88, FieldLifecycleFrames.ExitExperience(num2));
			}
			bool num3 = field.OnPlayerExit(playerRec.Slot, 0);
			if (field.UnregisterTunnelingPresence((byte)playerRec.Slot) == TunnelingPresenceChange.Disabled)
			{
				field.BroadcastField(85, Array.Empty<byte>());
			}
			field.BroadcastField(70, FieldLifecycleFrames.Exit((byte)playerRec.Slot));
			if (num3)
			{
				field.BroadcastFieldPlaying(74, field.Build0x4a());
			}
			if (!field.HasHumanInGameplay())
			{
				field.EndMatch(0);
				field.BroadcastLobby(field.BuildMatchEnd(0));
				flag = true;
			}
		}
		if (flag)
		{
			ctx.World.Bots.PublishBotLifecycles(field);
			ctx.World.SettleEndedMatchAsync(field);
		}
		Log.Info("combat", "[{0}] 0x46 salió de la partida para el game room (field {1} seat {2} flag {3}, status=2)", user.Slot, field.Id, playerRec.Slot, b);
	}

	private static bool Combat_CanHit(Field field, int targetSlot)
	{
		PlayerRec playerRec = field.RecAt(targetSlot);
		if (field.State == 2 && field.Phase != 0 && playerRec != null && playerRec.State == 4)
		{
			return field.Mode != 0;
		}
		return false;
	}

	private static int Combat_KillDiff(Field field, int targetSlot)
	{
		PlayerRec playerRec = field.RecAt(targetSlot);
		if (playerRec == null)
		{
			return 0;
		}
		if (playerRec.CounterA <= playerRec.CounterB)
		{
			return 0;
		}
		return playerRec.CounterA - playerRec.CounterB;
	}

	private static int Combat_ApplyExitExperiencePenalty(ClientSession u, byte differential)
	{
		uint num = CharacterProgression.ApplyCombatExitPenalty(u.CharExp, u.CharLevel, differential);
		u.CharExp = num;
		return (int)num;
	}

	private static int CountTeam(Field field, int team)
	{
		int num = 0;
		PlayerRec[] slots = field.Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if ((playerRec.State == 3 || playerRec.State == 4) && !playerRec.Dead && playerRec.Team == team)
			{
				num++;
			}
		}
		return num;
	}

	internal static void Op_0x3D_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(96);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(97);
			return;
		}
		byte b = ctx.P.Byte();
		Field field;
		PlayerRec playerRec = ReconRec(ctx, out field);
		if (playerRec == null || field == null)
		{
			return;
		}
		if (b == 0)
		{
			if (playerRec.WeaponState != 2)
			{
				return;
			}
			playerRec.WeaponState = 1;
		}
		else
		{
			if (playerRec.WeaponState != 1)
			{
				return;
			}
			playerRec.WeaponState = 2;
		}
		byte[] data = new byte[2]
		{
			(byte)playerRec.Slot,
			b
		};
		field.BroadcastField(61, data);
		Log.Ok("field", "[{0}] troca de arma dir={1} -> weapon={2} (slot {3}, state={4})", user.Slot, b, playerRec.WeaponState, playerRec.Slot, playerRec.State);
	}

	internal static void Op_0x3E_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(98);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(99);
			return;
		}
		Field field;
		PlayerRec playerRec = ReconRec(ctx, out field);
		if (playerRec == null || field == null)
		{
			return;
		}
		int num = -1;
		byte b;
		if (playerRec.State == 5)
		{
			b = 2;
		}
		else if (playerRec.Slot < 10)
		{
			b = 2;
			for (int i = 10; i < 20; i++)
			{
				if (field.Slots[i].State == 0)
				{
					num = i;
					b = 0;
					break;
				}
			}
		}
		else
		{
			b = 2;
			for (int j = 0; j < 10; j++)
			{
				if (field.Slots[j].State == 0)
				{
					num = j;
					b = 0;
					break;
				}
			}
		}
		if (b != 0)
		{
			user.SendMessage(62, new byte[1] { b });
			Log.Info("field", "[{0}] re-spawn negado (sin vaga, slot {1})", user.Slot, playerRec.Slot);
			return;
		}
		PlayerRec playerRec2 = field.Slots[num];
		byte b2 = (byte)playerRec.Slot;
		playerRec2.Session = playerRec.Session;
		playerRec2.State = playerRec.State;
		playerRec2.WeaponState = playerRec.WeaponState;
		playerRec2.Dead = playerRec.Dead;
		playerRec2.RoundScore = playerRec.RoundScore;
		playerRec2.CounterA = playerRec.CounterA;
		playerRec2.CounterB = playerRec.CounterB;
		playerRec2.ResultPoints = playerRec.ResultPoints;
		playerRec2.Cause = playerRec.Cause;
		if (playerRec2.Session != null)
		{
			playerRec2.Session.FieldSeat = (byte)num;
			playerRec2.Session.FieldObjectIndex = (ushort)num;
		}
		playerRec.Session = null;
		playerRec.State = 0;
		playerRec.WeaponState = 1;
		playerRec.Dead = false;
		playerRec.RoundScore = 0;
		playerRec.CounterA = 0;
		playerRec.CounterB = 0;
		playerRec.ResultPoints = 0u;
		playerRec.Cause = 0;
		if (field.MasterSlot == b2)
		{
			field.MasterSlot = num;
		}
		byte[] data = new byte[3]
		{
			0,
			b2,
			(byte)num
		};
		field.BroadcastField(62, data);
		Log.Ok("field", "[{0}] re-spawn slot {1} -> {2}", user.Slot, b2, num);
	}

	internal static void Op_0x3F_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(100);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(101);
			return;
		}
		if (user.SubStatus != 52)
		{
			user.Disconnect(102);
			return;
		}
		Field field = ReconField(ctx);
		if (field == null)
		{
			return;
		}
		PlayerRec[] slots = field.Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.State != 0 && playerRec.State != 5)
			{
				playerRec.State = 0;
			}
		}
		field.State = 0;
		Log.Ok("field", "[{0}] field {1} liberado (start-vote/desfaz)", user.Slot, field.Id);
	}

	internal static void Op_0x40_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		Field field;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(103);
		}
		else if (user.Status != 3)
		{
			user.Disconnect(104);
		}
		else if (ReconRec(ctx, out field) != null && field != null)
		{
			byte b = ctx.P.Byte();
			ClientSession victim;
			bool unauthorized;
			bool flag = ctx.World.TryRemoveFieldMember(user, b, out victim, out unauthorized);
			if (unauthorized)
			{
				user.Disconnect(105);
			}
			else if (flag && victim != null)
			{
				victim.SendRoomListState();
				Log.Ok("field", "[{0}] removeu seat {1}; vítima {2} voltou al lobby", user.Slot, b, victim.Slot);
			}
		}
	}

	internal static void Op_0x41_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(106);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(107);
			return;
		}
		Field field;
		PlayerRec playerRec = ReconRec(ctx, out field);
		if (playerRec == null || field == null)
		{
			return;
		}
		if (field.State == 2)
		{
			user.Disconnect(108);
			return;
		}
		if (field.Mode == 0)
		{
			user.Disconnect(109);
			return;
		}
		if (playerRec.Slot != field.MasterSlot)
		{
			user.Disconnect(110);
			return;
		}
		string text = ctx.P.CString(41);
		if (GameText.ByteCount(text) >= 41)
		{
			user.Disconnect(111);
			return;
		}
		string text2 = ctx.P.CString(9);
		if (GameText.ByteCount(text2) >= 9)
		{
			user.Disconnect(112);
			return;
		}
		string text3 = ctx.P.CString(201);
		if (GameText.ByteCount(text3) >= 201)
		{
			user.Disconnect(113);
			return;
		}
		if (ctx.P.Remaining < 6)
		{
			user.Disconnect(114);
			return;
		}
		byte b = ctx.P.Byte();
		byte mapId = b;
		ushort num = ctx.P.UInt16();
		byte b2 = ctx.P.Byte();
		byte b3 = ctx.P.Byte();
		if (b >= 22)
		{
			user.Disconnect(205);
			return;
		}
		if (num < 290 || num > 1210)
		{
			user.Disconnect(206);
			return;
		}
		if (b3 == 2)
		{
			if (b2 <= 12 || b2 >= 31)
			{
				user.Disconnect(207);
				return;
			}
		}
		else if (b3 == 3)
		{
			if (b2 <= 19 || b2 >= 51)
			{
				user.Disconnect(207);
				return;
			}
		}
		else if ((b3 == 0 || b3 >= 5) && b3 != 9)
		{
			user.Disconnect(114);
			return;
		}
		field.Name = text;
		field.MapId = mapId;
		field.MaxRounds = b2;
		field.RoundDurationSec = num;
		field.FragLimit = b;
		field.Mode = b3;
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteCString(text).WriteCString(text2).WriteCString(text3)
			.WriteByte(field.MapId)
			.WriteByte(field.MaxRounds)
			.WriteWord(field.RoundDurationSec)
			.WriteByte(field.FragLimit)
			.WriteByte(field.Mode);
		field.BroadcastField(65, packetWriter.ToArray());
		Log.Ok("field", "[{0}] config sala '{1}' mode={2} map={3} rounds={4} dur={5}", user.Slot, text, b3, field.MapId, b2, field.RoundDurationSec);
	}

	internal static void Op_0x42_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(115);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(116);
			return;
		}
		Field field;
		PlayerRec playerRec = ReconRec(ctx, out field);
		if (playerRec == null || field == null)
		{
			return;
		}
		if (playerRec.Slot != field.MasterSlot)
		{
			user.Disconnect(117);
			return;
		}
		byte b = ctx.P.Byte();
		if (b >= 20 || b == 8 || b == 9 || b == 18 || b == 19)
		{
			user.Disconnect(118);
			return;
		}
		byte b2 = ctx.P.Byte();
		if (field.Mode == 0)
		{
			return;
		}
		PlayerRec playerRec2 = field.RecAt(b);
		if (playerRec2 == null)
		{
			return;
		}
		if (b2 == 0)
		{
			if (playerRec2.State != 0)
			{
				return;
			}
			playerRec2.State = 5;
		}
		else
		{
			if (playerRec2.State != 5)
			{
				return;
			}
			playerRec2.State = 0;
		}
		byte[] data = new byte[2] { b, b2 };
		field.BroadcastField(66, data);
		Log.Ok("field", "[{0}] equip-lock slot={1} arg={2} -> state={3}", user.Slot, b, b2, playerRec2.State);
	}

	internal static void Op_0x4A_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(131);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(132);
			return;
		}
		Field field;
		PlayerRec playerRec = ReconRec(ctx, out field);
		if (playerRec == null || field == null)
		{
			return;
		}
		if (playerRec.Slot != field.MasterSlot)
		{
			user.Disconnect(133);
			return;
		}
		byte b = ctx.P.Byte();
		if (field.State != 2 || field.Mode != 0)
		{
			return;
		}
		switch (b)
		{
		case 2:
		{
			field.Wins0++;
			field.LosingSideWire = 1;
			PlayerRec[] slots = field.Slots;
			foreach (PlayerRec playerRec3 in slots)
			{
				if (playerRec3.Playing && playerRec3.Team == 0)
				{
					playerRec3.CounterA++;
				}
			}
			break;
		}
		case 3:
		{
			field.Wins1++;
			field.LosingSideWire = 0;
			PlayerRec[] slots = field.Slots;
			foreach (PlayerRec playerRec2 in slots)
			{
				if (playerRec2.Playing && playerRec2.Team == 1)
				{
					playerRec2.CounterB++;
				}
			}
			break;
		}
		default:
			return;
		}
		field.RoundEndReason = b;
		field.Phase = MatchPhase.RoundEnd;
		field.DeadlineMs = Environment.TickCount64 + 15000;
		field.BroadcastFieldPlaying(74, field.Build0x4a());
		Log.Ok("field", "[{0}] charge dir={1} (w0={2} w1={3})", user.Slot, b, field.Wins0, field.Wins1);
	}

	internal static void Op_0x4B_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(134);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(135);
			return;
		}
		Field field;
		PlayerRec playerRec = ReconRec(ctx, out field);
		if (playerRec == null || field == null)
		{
			return;
		}
		ushort num = ctx.P.UInt16();
		if (num > 200)
		{
			user.Disconnect(136);
		}
		else
		{
			if (field.State != 2 || playerRec.State != 4 || ctx.P.Remaining < num)
			{
				return;
			}
			byte[] array = ctx.P.Bytes(num);
			lock (field.SyncRoot)
			{
				field.RelayPlayerMovement(playerRec, array);
				if (user.BotInitialStateMatchId != field.MatchId)
				{
					user.BotInitialStateMatchId = field.MatchId;
					ctx.World.Bots.SendInitialStateTo(user, field, array);
				}
			}
			Log.Debug("field", "[{0}] move relay len={1} (slot {2})", user.Slot, num, playerRec.Slot);
		}
	}

	internal static void Op_0x4C_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(137);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(138);
			return;
		}
		Field field;
		PlayerRec playerRec = ReconRec(ctx, out field);
		if (playerRec == null || field == null)
		{
			return;
		}
		byte b = ctx.P.Byte();
		if (b > 19)
		{
			user.Disconnect(139);
			return;
		}
		ushort num = ctx.P.UInt16();
		if (num > 200)
		{
			user.Disconnect(140);
		}
		else
		{
			if (field.State != 2 || playerRec.State != 4)
			{
				return;
			}
			PlayerRec playerRec2 = field.RecAt(b);
			if (playerRec2 != null && playerRec2.State == 4 && playerRec2.Session != null && ctx.P.Remaining >= num)
			{
				byte[] bytes = ctx.P.Bytes(num);
				using PacketWriter packetWriter = new PacketWriter();
				packetWriter.WriteByte((byte)playerRec.Slot).WriteWord(num).WriteBytes(bytes);
				playerRec2.Session.SendMessage(75, packetWriter.ToArray());
				Log.Debug("field", "[{0}] action -> slot {1} len={2}", user.Slot, b, num);
			}
		}
	}

	internal static void Op_0x4D_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(141);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(142);
			return;
		}
		short num = ctx.P.Int16();
		short num2 = ctx.P.Int16();
		if (ReconRec(ctx, out Field field) == null || field == null)
		{
			return;
		}
		lock (field.SyncRoot)
		{
			if (field.State == 2 && field.Phase == MatchPhase.Playing && field.ApplyObjectivePair(num, num2))
			{
				field.BroadcastFieldPlaying(74, field.Build0x4a());
				Log.Ok("field", "[{0}] objetivo x={1} y={2} (w0={3} w1={4})", user.Slot, num, num2, field.Wins0, field.Wins1);
			}
		}
	}

	internal static void Op_0x4F_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(143);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(144);
			return;
		}
		byte b = (byte)(ctx.P.CanRead(1) ? ctx.P.Byte() : 0);
		byte b2 = (byte)(ctx.P.CanRead(1) ? ctx.P.Byte() : 0);
		uint num = (ctx.P.CanRead(4) ? ctx.P.UInt32() : 0u);
		uint num2 = (ctx.P.CanRead(4) ? ctx.P.UInt32() : 0u);
		uint num3 = (ctx.P.CanRead(4) ? ctx.P.UInt32() : 0u);
		if (b > 8)
		{
			Log.Warn("field", "[{0}] 0x4f causa no documentada {1} (killer={2} detalle={3}/{4}/{5}) — reporte ignorado sin cerrar la sesion (v925)", user.Slot, b, b2, num, num2, num3);
			return;
		}
		Field field;
		PlayerRec playerRec = ReconRec(ctx, out field);
		if (b2 > 19)
		{
			if (field != null && playerRec != null)
			{
				lock (field.SyncRoot)
				{
					if (BotAuthoritativeDeathPolicy.IsClientEcho(field, playerRec, b2))
					{
						Log.Info("bot-combat", "field={0} vitima={1} eco 0x4f ignorado killerReportado={2} killerAutoritativo={3}", field.Id, playerRec.Slot, b2, playerRec.Vitals.LastDamageSourceSeat);
						return;
					}
				}
			}
			Log.Warn("field", "[{0}] 0x4f killer fuera de rango {1} (cause={2}) — reporte ignorado sin cerrar la sesion (v925)", user.Slot, b2, b);
			return;
		}
		if (field == null || playerRec == null)
		{
			Log.Warn("field", "[{0}] 0x4f Die sin field/seat", user.Slot);
			return;
		}
		int slot = playerRec.Slot;
		lock (field.SyncRoot)
		{
			if (field.Mode == 2 || field.Mode == 3)
			{
				user.ActionCounterA = 0;
				user.ActionCounterB = 0;
			}
			if (field.State != 2 || field.Phase != MatchPhase.Playing || playerRec.State != 4 || playerRec.Dead)
			{
				Log.Debug("field", "[{0}] 0x4f Die ignorado (estado field={1} fase={2} rec={3} dead={4})", user.Slot, field.State, field.Phase, playerRec.State, playerRec.Dead);
				return;
			}
			BotVector botVector = new BotVector(BitConverter.UInt32BitsToSingle(num), BitConverter.UInt32BitsToSingle(num2), BitConverter.UInt32BitsToSingle(num3));
			DeathReportResult deathReportResult = field.ApplyReportedDeath(slot, b2, b, (botVector == BotVector.Zero) ? null : new BotVector?(botVector), Environment.TickCount64);
			if (deathReportResult.Processed)
			{
				byte[] data = FieldLifecycleFrames.Death((byte)slot, b, b2, deathReportResult.ScoreA, deathReportResult.ScoreB);
				field.BroadcastFieldPlaying(79, data);
				Log.Ok("field", "[{0}] 0x4f Die — seat {1} cause {2} killer {3} (scoreA={4} scoreB={5})", user.Slot, slot, b, b2, deathReportResult.ScoreA, deathReportResult.ScoreB);
				ctx.World.CreditQuestKill(field, slot, b2);
				ctx.World.CreditKillRanking(field, slot, b2);
				ctx.World.DropEventLetter(field, slot);
				if (field.Phase == MatchPhase.RoundEnd)
				{
					field.BroadcastFieldPlaying(74, field.Build0x4a());
					ctx.World.LadderRoundEnded(field);
				}
			}
		}
	}

	internal static void Op_0x50_Recon(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(147);
			return;
		}
		if (user.Status != 3)
		{
			user.Disconnect(148);
			return;
		}
		Field field;
		PlayerRec playerRec = ReconRec(ctx, out field);
		if (field == null || playerRec == null)
		{
			Log.Warn("field", "[{0}] 0x50 GameResult sin field/seat", user.Slot);
			return;
		}
		int slot = playerRec.Slot;
		if (!field.CanAcceptGamePoint())
		{
			Log.Warn("field", "[{0}] 0x50 fora de estado (mode={1} state={2} fase={3}) -> DISC 0x95", user.Slot, field.Mode, field.State, field.Phase);
			user.Disconnect(149);
			return;
		}
		if (!ctx.P.CanRead(8))
		{
			Log.Warn("field", "[{0}] 0x50 truncado ({1} bytes: {2}) -> DISC 0x97", user.Slot, ctx.Raw.Length, Convert.ToHexString(ctx.Raw));
			user.Disconnect(151);
			return;
		}
		uint num = ctx.P.UInt32();
		uint num2 = ctx.P.UInt32();
		bool num3 = ctx.P.CanRead(15);
		byte flag = (byte)(num3 ? ctx.P.Byte() : 0);
		uint metricA = (num3 ? ctx.P.UInt32() : 0u);
		uint metricB = (num3 ? ctx.P.UInt32() : 0u);
		uint metricC = (num3 ? ctx.P.UInt32() : 0u);
		ushort num4 = (ushort)((num3 && ctx.P.CanRead(2)) ? ctx.P.UInt16() : 0);
		byte b;
		if (num3)
		{
			b = field.GamePointOutcome((byte)slot, num4);
		}
		else
		{
			b = field.ResolveGamePointOutcome((byte)slot, (byte)num);
			GamePointLimit gamePointLimit = GamePointRules.ServerAward(field.Mode, field.Round, field.MaxRounds, b);
			Log.Info("field", "[{0}] 0x50 corto v925 ({1}): resultado cliente {2} -> {3}, exp {4} oro {5}", user.Slot, Convert.ToHexString(ctx.Raw), (byte)num, b, gamePointLimit.MaxExp, gamePointLimit.MaxGold);
			num = gamePointLimit.MaxExp;
			num2 = gamePointLimit.MaxGold;
		}
		if (!GamePointRules.IsValid(field.Mode, field.Round, field.MaxRounds, num, num2))
		{
			Log.Warn("field", "[{0}] Wrong Game Point! Exp:{1} Gold:{2} -> DISC 0x97", user.Slot, num, num2);
			user.Disconnect(151);
			return;
		}
		uint exp = user.RewardBonusExp(num);
		uint gold = user.RewardBonusGold(num2);
		GamePointIdentity identity = new GamePointIdentity(field.MatchId, field.Round, user.ActiveCharId, user.GameInfoId);
		GamePointTarget target = new GamePointTarget(field, playerRec, (byte)slot);
		IReadOnlyList<EquippedCellState> equippedCellStates = user.GetEquippedCellStates();
		long nowMarker = StageLevelFreePolicy.CurrentMinuteMarker(DateTime.Now);
		uint[] array = new uint[3];
		for (int i = 0; i < array.Length; i++)
		{
			int num5;
			if (i < equippedCellStates.Count && equippedCellStates[i].RowId > 0)
			{
				int itemId = equippedCellStates[i].ItemId;
				num5 = ((itemId >= 8000 && itemId < 9000) ? 1 : 0);
			}
			else
			{
				num5 = 0;
			}
			bool equipped = (byte)num5 != 0;
			array[i] = TimedEffectRules.CellExp(GamePointRules.CellExp(num, equipped), user.Effects, nowMarker);
		}
		CompetitiveGamePoint gamePoint = new CompetitiveGamePoint(identity, target, new GamePointAward(exp, gold), array);
		GamePointAux aux = new GamePointAux(flag, metricA, metricB, metricC, num4, b);
		CompleteGamePointAsync(ctx, gamePoint, aux);
	}

	private static async Task CompleteGamePointAsync(HandlerContext ctx, CompetitiveGamePoint gamePoint, GamePointAux aux)
	{
		GamePointSettlementResult result = await ctx.World.ApplyCompetitiveGamePointAsync(ctx.User, gamePoint);
		if (result.Status != 0 && ctx.User.Connected)
		{
			if (result.LevelUps > 0)
			{
				CharacterProgressionState progression = result.Progression;
				SendLobbyMsg(ctx, 81, ProgressionResponseBodies.LevelUp(progression.Level, progression.LevelPoint));
			}
			LifetimeMatchRecord lifetimeMatchRecord = Field.ProjectOutcome(aux.Outcome, new LifetimeMatchRecord(ctx.User.CharWin, ctx.User.CharLose, ctx.User.CharDraw));
			GamePointResultSnapshot snapshot = new GamePointResultSnapshot(ctx.User.GameInfoId, gamePoint.Gold, ctx.User.ActiveCharId, result.Progression, lifetimeMatchRecord.Win, lifetimeMatchRecord.Lose, lifetimeMatchRecord.Draw, ctx.User.GetGamePointCellStates());
			SendField(ctx, 10, GamePointResultFrames.Build(snapshot));
			if (result.Status == GamePointSettlementStatus.Applied)
			{
				ctx.User.SendCellLevels925();
			}
			if (aux.Outcome == 1)
			{
				await ctx.World.AdvanceQuestAsync(ctx.User, (gamePoint.Field.Mode == 9) ? QuestProgressEvent.ZombieHuntWin(gamePoint.Field.RecAt(gamePoint.Seat)?.Zombie ?? false, gamePoint.Field.MapId) : QuestProgressEvent.Win(gamePoint.Field.Mode, gamePoint.Field.MapId));
			}
			if (result.Status == GamePointSettlementStatus.Applied)
			{
				await ctx.User.OnRoundFinished925Async();
			}
			Log.Ok("field", "[{0}] 0x50 GameResult {1} — exp={2} gold={3} aux={4:X2}/{5:X8}/{6:X8}/{7:X8}/{8:X4} (seat {9} field {10})", ctx.User.Slot, result.Status, gamePoint.Exp, gamePoint.Gold, aux.Flag, aux.MetricA, aux.MetricB, aux.MetricC, aux.Tail, gamePoint.Seat, gamePoint.Field.Id);
		}
	}

	private static void Op_Dissolve925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.BeginDissolve925(context.Raw);
		}
	}

	private static void Op_RandomRoll925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.BeginRandomRoll925(context.Raw);
		}
	}

	private static void Op_RandomReset925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.ResetRandomEnchant925();
		}
	}

	private static void Op_RandomDecide925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.BeginRandomDecide925(context.Raw);
		}
	}

	private static void Op_Decompose925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.BeginDecompose925(context.Raw);
		}
	}

	private static void Op_Develop925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.BeginDevelop925(context.Raw);
		}
	}

	private static void Op_GradeUp925(HandlerContext context)
	{
		if (Accepts925Session(context))
		{
			context.User.BeginGradeUp925(context.Raw);
		}
	}

	private static void Op_ChannelCharacters(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(221);
			return;
		}
		ctx.World.SendChannelSnapshot(user, 8);
		Log.Debug("channel", "[{0}] lista de miembros del canal {1}", user.Slot, user.ChannelId);
	}

	private static void Op_SessionCleanup(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (user.FieldSecondary)
		{
			if (user.Status == 2)
			{
				ctx.World.LeaveChannel(user, notify: true);
				user.Status = 1;
			}
			ctx.World.LeaveField(user);
			user.ActiveCharId = 0;
			user.InField = false;
			user.FieldSecondary = false;
			user.FieldId = -1;
			Log.Debug("channel", "[{0}] session cleanup; personaje desmarcado", user.Slot);
		}
	}

	private static void Op_ChannelFieldPingRequest(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(46);
		}
		else
		{
			if (user.Status != 3 || !ctx.P.CanRead(6))
			{
				return;
			}
			ushort num = ctx.P.UInt16();
			uint value = ctx.P.UInt32();
			if (num >= ctx.World.Config.MaxField)
			{
				user.Disconnect(47);
				return;
			}
			Field field = ctx.World.GetField(num);
			if (field == null)
			{
				return;
			}
			ClientSession clientSession = field.RecAt(field.MasterSlot)?.Session;
			if (field.State != 0 && clientSession != null)
			{
				using (PacketWriter packetWriter = new PacketWriter())
				{
					packetWriter.WriteWord(user.Slot).WriteUInt32(value);
					clientSession.SendLobby(Prefix(41, packetWriter.ToArray()));
				}
			}
		}
	}

	private static void Op_ChannelFieldPingResponse(HandlerContext ctx)
	{
		ClientSession user = ctx.User;
		if (!user.InField || !user.FieldSecondary)
		{
			user.Disconnect(48);
		}
		else
		{
			if (user.Status != 3 || !ctx.P.CanRead(6))
			{
				return;
			}
			ushort num = ctx.P.UInt16();
			uint value = ctx.P.UInt32();
			if (num >= ctx.World.MaxUser)
			{
				user.Disconnect(49);
				return;
			}
			ClientSession session = ctx.World.GetSession(num);
			if (session?.Status == 2)
			{
				using (PacketWriter packetWriter = new PacketWriter())
				{
					packetWriter.WriteWord((ushort)user.FieldId).WriteUInt32(value);
					session.SendLobby(Prefix(42, packetWriter.ToArray()));
				}
			}
		}
	}

	private static void Op_SuccessUdp(HandlerContext context)
	{
		context.User.BeginSuccessUdp(context.Raw);
	}

	private static void Op_InventoryStackPotion(HandlerContext context)
	{
		context.User.BeginInventoryStackPotion(context.Raw);
	}

	private static void Op_InventorySplitPotion(HandlerContext context)
	{
		context.User.BeginInventorySplitPotion(context.Raw);
	}

	private static void Op_InventoryArrange925(HandlerContext context)
	{
		context.User.BeginInventoryArrange(context.Raw);
	}

	private static void Op_InventoryMove(HandlerContext context)
	{
		context.User.BeginInventoryMove(context.Raw);
	}

	private static void Op_InventoryBuy(HandlerContext context)
	{
		context.User.BeginInventoryBuy(context.Raw);
	}

	private static void Op_InventorySell(HandlerContext context)
	{
		context.User.BeginInventorySell(context.Raw);
	}

	private static void Op_InventoryBuyBag(HandlerContext context)
	{
		context.User.BeginInventoryBuyBag(context.Raw);
	}

	private static void Op_InventoryBuyCharacterSlot(HandlerContext context)
	{
		context.User.BeginInventoryBuyCharacterSlot(context.Raw);
	}

	private static void Op_InventoryBuyPowerUser(HandlerContext context)
	{
		context.User.BeginInventoryBuyPowerUser(context.Raw);
	}

	private static void Op_PresentPeek(HandlerContext context)
	{
		context.User.BeginPresentPeek(context.Raw);
	}

	private static void Op_PresentAccept(HandlerContext context)
	{
		context.User.BeginPresentAccept(context.Raw);
	}

	private static void Op_PresentDispose(HandlerContext context)
	{
		context.User.BeginPresentDispose(context.Raw);
	}

	private static void Op_InventoryBuyPotionSlot(HandlerContext context)
	{
		context.User.BeginInventoryBuyPotionSlot();
	}

	private static void Op_InventoryBuyStageRankClear(HandlerContext context)
	{
		context.User.BeginInventoryBuyStageRankClear();
	}

	private static void Op_InventoryBuyStageLevelFree(HandlerContext context)
	{
		context.User.BeginInventoryBuyStageLevelFree();
	}

	private static void Op_FieldGameStagePoint(HandlerContext context)
	{
		context.User.BeginFieldGameStagePoint(context.Raw);
	}

	private static void Op_FieldList(HandlerContext context)
	{
		context.User.BeginFieldList(context.Raw);
	}

	private static void Op_FieldEnter(HandlerContext context)
	{
		context.User.BeginFieldEnter(context.Raw);
	}

	private static void Op_FieldQuickEnter(HandlerContext context)
	{
		context.User.BeginFieldQuickEnter();
	}

	private static void Op_FieldCreate(HandlerContext context)
	{
		context.User.BeginFieldCreate(context.Raw);
	}

	private static void Op_FieldExit(HandlerContext context)
	{
		context.User.BeginFieldExit();
	}

	private static void Op_FieldGameRoundStart(HandlerContext context)
	{
		context.User.BeginFieldGameRoundStart();
	}

	private static void Op_FieldGameRoundStartPk(HandlerContext context)
	{
		context.User.BeginFieldGameRoundStartPk();
	}

	private static void Op_DisconnectNotText(HandlerContext context)
	{
		Log.Info("[RW] ### CWorld::NetworkMessageDisconnect # Disconnect 1 Not Text");
		context.User.Disconnect(1);
	}

	private static void Op_PresentPage(HandlerContext context)
	{
		if (!context.User.Authenticated || !context.User.SlotActive)
		{
			context.User.Disconnect(2);
		}
		else
		{
			context.User.BeginPresentPage(context.Raw);
		}
	}

	private static void Op_PresentAccept925(HandlerContext context)
	{
		if (Present925Guard(context))
		{
			context.User.BeginPresentAccept925(context.Raw);
		}
	}

	private static void Op_PresentReject925(HandlerContext context)
	{
		if (Present925Guard(context))
		{
			context.User.BeginPresentReject925(context.Raw);
		}
	}

	private static void Op_PresentDetail925(HandlerContext context)
	{
		if (Present925Guard(context))
		{
			context.User.BeginPresentDetail925(context.Raw);
		}
	}

	private static bool Present925Guard(HandlerContext context)
	{
		if (!context.User.Authenticated || !context.User.SlotActive)
		{
			context.User.Disconnect(2);
			return false;
		}
		return true;
	}

	private static void Op_Client925EmptyRequest(HandlerContext context)
	{
		if (!context.User.Authenticated || !context.User.SlotActive)
		{
			context.User.Disconnect(2);
			return;
		}
		Log.Debug("client", "[{0}] solicitud v925 0x{1:X2} vacía consumida ({2} B)", context.User.Slot, context.Opcode, context.Raw.Length);
	}

	private static void Op_Client925LargeReport(HandlerContext context)
	{
		if (!context.User.Authenticated || !context.User.SlotActive)
		{
			context.User.Disconnect(2);
			return;
		}
		int num = Math.Min(context.Raw.Length, 24);
		string text = ((num > 0) ? Convert.ToHexString(context.Raw.AsSpan(0, num)) : "<vacío>");
		Log.Debug("client", "[{0}] relato v925 0xA7 consumido ({1} B, inicio={2}{3})", context.User.Slot, context.Raw.Length, text, (context.Raw.Length > num) ? "…" : "");
	}

	private static void Op_Client925FileReport(HandlerContext context)
	{
		byte[] raw = context.Raw;
		byte b = (byte)((raw.Length != 0) ? raw[0] : 0);
		ushort num = (ushort)((raw.Length >= 3) ? BitConverter.ToUInt16(raw, 1) : 0);
		uint num2 = ((raw.Length >= 7) ? BitConverter.ToUInt32(raw, 3) : 0u);
		uint num3 = ((raw.Length >= 44) ? BitConverter.ToUInt32(raw, 40) : 0u);
		string text = "";
		if (raw.Length > 7)
		{
			int num4 = Array.IndexOf(raw, (byte)0, 7);
			if (num4 < 0)
			{
				num4 = raw.Length;
			}
			text = Encoding.ASCII.GetString(raw, 7, Math.Min(num4 - 7, 32));
		}
		string fingerprint = context.User.Fingerprint925;
		Log.Debug("client", "[{0}] relato v925 0x88 (flag={1} u16={2} u32={3} hash={4} cola={5})", context.User.Slot, b, num, num2, (text.Length == 0) ? "<vacío>" : text, num3);
		if (fingerprint.Length == 32 && text.Length == 32 && !string.Equals(text, fingerprint, StringComparison.OrdinalIgnoreCase))
		{
			Log.Warn("client", "[{0}] huella v925 informada ({1}) != huella configurada ({2})", context.User.Slot, text, fingerprint.ToUpperInvariant());
		}
	}

	private static void Op_ItemUse925(HandlerContext context)
	{
		if (!context.User.Authenticated || !context.User.SlotActive)
		{
			context.User.Disconnect(2);
		}
		else
		{
			context.User.BeginItemUse925(context.Raw);
		}
	}

	private static void Op_StageBossKill925(HandlerContext context)
	{
		if (AcceptsEventShop(context) && context.User.Status == 3 && StageBossKillReport.TryParse(context.Raw, out var report))
		{
			context.User.BeginStageBossKill925(report);
		}
	}

	private static void Op_StageDropClaim925(HandlerContext context)
	{
		if (AcceptsEventShop(context) && context.User.Status == 3 && StageDropClaimRequest.TryParse(context.Raw, out var request))
		{
			context.User.BeginStageDropClaim925(request);
		}
	}

	private static void Op_StatBuffUse925(HandlerContext context)
	{
		if (WindowUseAllowed(context))
		{
			context.User.BeginStatBuffUse925(context.Raw);
		}
	}

	private static void Op_PuStatUse925(HandlerContext context)
	{
		if (WindowUseAllowed(context))
		{
			context.User.BeginPuStatUse925(context.Raw);
		}
	}

	private static void Op_PostMarkRemove925(HandlerContext context)
	{
		if (WindowUseAllowed(context))
		{
			context.User.BeginPostMarkRemove925(context.Raw);
		}
	}

	private static void Op_AdventurerPackage925(HandlerContext context)
	{
		if (WindowUseAllowed(context))
		{
			context.User.BeginAdventurerPackage925(context.Raw);
		}
	}

	private static void Op_PostPackage925(HandlerContext context)
	{
		if (WindowUseAllowed(context))
		{
			context.User.BeginPostPackage925(context.Raw);
		}
	}

	private static void Op_PartCapsule925(HandlerContext context)
	{
		if (WindowUseAllowed(context))
		{
			context.User.BeginPartCapsule925(context.Raw);
		}
	}

	private static void Op_RandomCube925(HandlerContext context)
	{
		if (WindowUseAllowed(context))
		{
			context.User.BeginRandomCube925(context.Raw);
		}
	}

	private static void Op_Dye925(HandlerContext context)
	{
		if (WindowUseAllowed(context))
		{
			context.User.BeginDye925(context.Raw);
		}
	}

	private static bool WindowUseAllowed(HandlerContext context)
	{
		if (!context.User.Authenticated || !context.User.SlotActive)
		{
			context.User.Disconnect(2);
			return false;
		}
		return true;
	}
}
