using System;
using System.Buffers.Binary;
using System.Collections;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.Diagnostics.CodeAnalysis;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Threading;
using System.Threading.Tasks;
using RakionServer.Common;
using RakionServer.World.BotEngine;
using RakionServer.World.CharSelect;
using RakionServer.World.Database;
using RakionServer.World.Domain;
using RakionServer.World.Handlers;

namespace RakionServer.World.Network;

public sealed class ClientSession
{
	[CompilerGenerated]
	private sealed class _003CEquippedCombatRows_003Ed__839 : IEnumerable<EquippedRow>, IEnumerable, IEnumerator<EquippedRow>, IEnumerator, IDisposable
	{
		private int _003C_003E1__state;

		private EquippedRow _003C_003E2__current;

		private int _003C_003El__initialThreadId;

		public ClientSession _003C_003E4__this;

		private int _003Cslot_003E5__2;

		EquippedRow IEnumerator<EquippedRow>.Current
		{
			[DebuggerHidden]
			get
			{
				return _003C_003E2__current;
			}
		}

		object IEnumerator.Current
		{
			[DebuggerHidden]
			get
			{
				return _003C_003E2__current;
			}
		}

		[DebuggerHidden]
		public _003CEquippedCombatRows_003Ed__839(int _003C_003E1__state)
		{
			this._003C_003E1__state = _003C_003E1__state;
			_003C_003El__initialThreadId = Environment.CurrentManagedThreadId;
		}

		[DebuggerHidden]
		void IDisposable.Dispose()
		{
			_003C_003E1__state = -2;
		}

		private bool MoveNext()
		{
			int num = _003C_003E1__state;
			ClientSession clientSession = _003C_003E4__this;
			if (num != 0)
			{
				if (num != 1)
				{
					return false;
				}
				_003C_003E1__state = -1;
				goto IL_0077;
			}
			_003C_003E1__state = -1;
			_003Cslot_003E5__2 = 0;
			goto IL_0087;
			IL_0077:
			_003Cslot_003E5__2++;
			goto IL_0087;
			IL_0087:
			if (_003Cslot_003E5__2 < 11)
			{
				if (clientSession._potionSlot[_003Cslot_003E5__2] != 0)
				{
					_003C_003E2__current = new EquippedRow(clientSession.RowSockets(clientSession._potionRowId[_003Cslot_003E5__2]), clientSession.RowGrade(clientSession._potionRowId[_003Cslot_003E5__2]));
					_003C_003E1__state = 1;
					return true;
				}
				goto IL_0077;
			}
			return false;
		}

		bool IEnumerator.MoveNext()
		{
			//ILSpy generated this explicit interface implementation from .override directive in MoveNext
			return this.MoveNext();
		}

		[DebuggerHidden]
		void IEnumerator.Reset()
		{
			throw new NotSupportedException();
		}

		[DebuggerHidden]
		IEnumerator<EquippedRow> IEnumerable<EquippedRow>.GetEnumerator()
		{
			_003CEquippedCombatRows_003Ed__839 result;
			if (_003C_003E1__state == -2 && _003C_003El__initialThreadId == Environment.CurrentManagedThreadId)
			{
				_003C_003E1__state = 0;
				result = this;
			}
			else
			{
				result = new _003CEquippedCombatRows_003Ed__839(0)
				{
					_003C_003E4__this = _003C_003E4__this
				};
			}
			return result;
		}

		[DebuggerHidden]
		IEnumerator IEnumerable.GetEnumerator()
		{
			return ((IEnumerable<EquippedRow>)this).GetEnumerator();
		}
	}

	private readonly Dictionary<int, ushort> _appearanceByRow = new Dictionary<int, ushort>();

	public const int SeqWrap = 65000;

	private readonly Socket _sock;

	private readonly WorldServer _server;

	private readonly CancellationTokenSource _cts = new CancellationTokenSource();

	private readonly SemaphoreSlim _storageMutationLock = new SemaphoreSlim(1, 1);

	private int _inventoryMutationInProgress;

	private readonly SemaphoreSlim _lotteryPurchaseLock = new SemaphoreSlim(1, 1);

	public byte GameSeq;

	public byte LastGameplayFeedbackSeq;

	public byte LastGameplayFeedbackState;

	public volatile bool GameplayClockFeedbackSeen;

	public Guid GameplayStatusBeatMatchId;

	private int _gameClockStarted;

	public volatile bool ShopBuyInProgress;

	public Guid BotInitialStateMatchId;

	public Guid PlayerSpawnMatchId;

	private readonly InventoryUiState _inventoryUiState = new InventoryUiState();

	public byte PendingRoomMap;

	public byte PendingRoomMode;

	public ushort PendingRoomDurationSec;

	public byte PendingRoomRounds;

	public string PendingRoomName = "";

	public ushort FieldTargetIndex;

	public byte FieldTargetOwner;

	public int ActionCounterA;

	public ushort ActionCounterB;

	public byte FieldRecordState;

	public ushort FieldObjectIndex = 20;

	public byte FieldSeat = 20;

	public bool ExpBonusActive;

	public bool PuActive;

	private ushort _clientSeq;

	private long _lastKeepAliveTick = Environment.TickCount64;

	private int _gameGuardChallengeSent;

	private readonly int[] _potionSlot = new int[23];

	private readonly int[] _potionCount = new int[23];

	private readonly int[] _potionLevel = new int[23];

	private readonly int[] _potionRowId = new int[23];

	private readonly bool[] _fieldPotionUsed = new bool[23];

	private readonly int[] _fieldPotionPending = new int[23];

	private readonly object _fieldPotionSync = new object();

	private bool _activeZonePaintPending;

	private bool _charSelectInventoryPrimed;

	private bool _charSelectPrimePanelClosed;

	public readonly PacketCrypto Crypto = new PacketCrypto();

	private readonly object _sendLock = new object();

	private readonly Dictionary<int, uint> _dyeByRow = new Dictionary<int, uint>();

	private PendingEnchant? _pendingEnchant;

	private byte[]? _lastEnchantCommit;

	private PendingEnchant? _lastCommittedEnchant;

	private DateTime _lastEnchantCommitAt;

	private static readonly TimeSpan Enchant20Horizon = TimeSpan.FromDays(30);

	private const int Enchant20NoticeDelayMs = 2500;

	private bool _cashReturnSent;

	private bool _premiumPacksSent;

	private bool _lobbyReached;

	private bool _enchant20Pending;

	private uint _enchant20SentUntil;

	private int _premiumPackBusy;

	private readonly Dictionary<int, long> _boxExpByRow = new Dictionary<int, long>();

	private readonly Dictionary<int, ItemGrade> _gradeByRow = new Dictionary<int, ItemGrade>();

	private readonly Dictionary<int, (int Limit, int Start)> _boxLimitByRow = new Dictionary<int, (int, int)>();

	private readonly HashSet<int> _boxPostedRows = new HashSet<int>();

	private readonly ConcurrentDictionary<int, LadderRecord> _ladderRecords = new ConcurrentDictionary<int, LadderRecord>();

	private int _lobbyReturnTicket;

	private long _stageResultTick;

	private int _mailCount = -1;

	private long _lastMegaphoneTicks;

	private int _powerPackBusy;

	private bool _matchPowerUserSnapshot;

	private double _matchExpMultiplier = 1.0;

	private double _matchGoldMultiplier = 1.0;

	private const int LegacyRosterCellCount = 19;

	private RoomListQuery _roomListQuery = RoomListQuery.DefaultAvailable;

	private byte[]? _roomCreatePayload;

	private readonly Dictionary<int, ushort[]> _socketsByRow = new Dictionary<int, ushort[]>();

	private int _creatureComboCount = -1;

	private const int CreatureComboNoticeDelayMs = 2500;

	private byte[]? _tutorialState925;

	private bool _equipmentBridge925Enabled;

	private const int VoluntaryExitCloseDelayMs = 250;

	private const int DefaultEntryAckDelayMs = 0;

	private const int DefaultActiveZonePaintDelayMs = 900;

	public byte ClanGrade { get; set; }

	public ushort Slot { get; }

	public string RemoteIp { get; }

	public bool Connected { get; private set; }

	public bool Authenticated { get; set; }

	public bool SlotActive { get; set; }

	public bool SecondActive { get; set; }

	public string ExpectedSessionName { get; set; } = "";


	public string UserId { get; set; } = "";


	public int Authority { get; set; }

	public int Country { get; set; }

	public string BuddyName { get; set; } = "";


	public bool TutorialClear { get; set; }

	public WorldDatabaseInfo? Game { get; set; }

	public ChatSessionState ChatState { get; } = new ChatSessionState();


	public bool IsGm => Authority > 0;

	public bool GmObserverMode { get; set; }

	public bool FieldObserver { get; set; }

	public byte Status { get; set; }

	public byte SubStatus { get; set; }

	public int GroupId { get; set; }

	public int ChannelId { get; set; } = -1;


	public byte ChannelSlot { get; set; } = byte.MaxValue;


	public string CharName { get; set; } = "";


	public int ClanId { get; set; }

	public string ClanName { get; private set; } = "";


	public ClanEmblem ClanEmblem { get; private set; }

	public bool InField { get; set; }

	public bool FieldSecondary { get; set; }

	public int FieldId { get; set; } = -1;


	public int RoomId { get; set; } = -1;


	public IPEndPoint? UdpEndpoint1 { get; private set; }

	public IPEndPoint? UdpEndpoint2 { get; private set; }

	public IPEndPoint? UdpAdvertisedEndpoint { get; private set; }

	public IPEndPoint? UdpObservedEndpoint => UdpEndpoint1 ?? UdpEndpoint2;

	public IPEndPoint? UdpEndpoint => UdpEndpoint2 ?? UdpEndpoint1;

	public uint UdpKey { get; set; }

	public int ConnectionLogId { get; set; }

	public ushort DisconnectReason { get; private set; }

	public byte VerifyMode { get; set; }

	public string Fingerprint925 { get; set; } = Environment.GetEnvironmentVariable("RAKION_CLIENT_FINGERPRINT925") ?? "";


	public int WorldEchoValue { get; set; }

	public uint Gold { get; set; }

	public uint Cash { get; set; }

	public byte BagCount { get; set; } = 1;


	public byte CharacterSlotCount { get; set; } = 3;


	public byte PotionSlotCount { get; set; } = 3;


	public uint StageLevelFreeMarker { get; set; }

	public uint ServerTimeMarker { get; set; }

	public uint PowerTimeMarker { get; set; }

	public int PreviewCharId { get; set; } = -1;


	public int ActiveCharId { get; set; }

	public int GameInfoId { get; set; } = -1;


	private bool InventoryMutationInProgress
	{
		get
		{
			if (!ShopBuyInProgress)
			{
				return Volatile.Read(ref _inventoryMutationInProgress) != 0;
			}
			return true;
		}
	}

	public List<int> BoxItems { get; set; } = new List<int>(new int[120]);


	public List<int> BoxCount { get; set; } = new List<int>(new int[120]);


	public List<int> BoxLevel { get; set; } = new List<int>(new int[120]);


	public List<int> BoxRowId { get; set; } = new List<int>(new int[120]);


	public List<UserItem> Items { get; set; } = new List<UserItem>();


	public byte CharLevel { get; set; } = 1;


	public byte CharClass { get; set; }

	public TimedEffects Effects { get; set; }

	public byte Advance { get; set; }

	public long CharExp { get; set; }

	public byte[]? StageRanks { get; set; }

	public uint CharWin { get; set; }

	public uint CharLose { get; set; }

	public uint CharDraw { get; set; }

	public uint CharLevelPoint { get; set; }

	public uint PowerLevelPoint { get; set; }

	public ushort[] Stats { get; } = new ushort[10];


	public CharList? LoginCharList { get; set; }

	public Guid StageRunId { get; private set; }

	public byte ActiveStageId { get; private set; }

	public byte StageRunPreviousBestRank { get; private set; }

	public bool StageRunCleared { get; private set; }

	public IReadOnlyList<CellProgressionChange>? StageRunCellChanges { get; set; }

	public IPAddress? LocalAddress { get; }

	private static int Today => EventBlock2Rules.Day(DateTime.Now);

	internal bool Enchant20Pending => _enchant20Pending;

	internal GachaRound? Gacha { get; set; }

	private bool CharSelectPreviewPrimeActive
	{
		get
		{
			if (_charSelectInventoryPrimed && ActiveCharId <= 0)
			{
				return !InField;
			}
			return false;
		}
	}

	private bool CharSelectPreviewPaintAllowed => CharSelectInventoryPrimePolicy.AllowsPaint(_charSelectInventoryPrimed, _charSelectPrimePanelClosed, ActiveCharId, InField);

	public IReadOnlyList<ActiveZone925Frames.Record>? LoginActiveZone { get; set; }

	public bool IsLadder { get; internal set; }

	internal byte LadderSearchMode { get; set; }

	public LadderRecord Ladder
	{
		get
		{
			if (ActiveCharId <= 0 || !_ladderRecords.TryGetValue(ActiveCharId, out var value))
			{
				return LadderRecord.New;
			}
			return value;
		}
	}

	private static int CharSelectDressDelayMs => CharSelectDress925.ParseDelay(Environment.GetEnvironmentVariable("RAKION_V925_CHARSEL_DRESS_MS"));

	private static int CharSelectInventoryPrimeDelayMs => CharSelectInventoryPrimePolicy.ParseDelay(Environment.GetEnvironmentVariable("RAKION_V925_CHARSEL_PRIME_MS"));

	private static int LoginAdditionalDelayMs => LoginAdditionalDelayPolicy.Parse(Environment.GetEnvironmentVariable("RAKION_V925_LOGIN_0D_DELAY_MS"));

	private static int[] LoginRelistDelaysMs => LoginRelistPolicy.ParseDelays(Environment.GetEnvironmentVariable("RAKION_V925_LOGIN_RELIST_MS"));

	public bool LoginRewardShown { get; private set; }

	public uint LuckyKeys { get; set; }

	public DateTime? PowerPackExpiresAt { get; set; }

	internal uint PowerPackMarker
	{
		get
		{
			if (!PowerPackRules.IsActive(PowerPackExpiresAt, DateTime.Now))
			{
				return 0u;
			}
			return LimitedSaleRules.EndMarker(PowerPackExpiresAt.Value);
		}
	}

	public DateTime? PuExpiresAt { get; set; }

	internal ActiveQuest? Quest { get; set; }

	internal RefineState Refine { get; set; } = RefineState.Empty;


	internal PendingRandomEnchant? PendingRandomEnchant { get; set; }

	private bool SuperModeAllowed => RoomRuleOptions925.SuperAllowed(_server.SuperModeEventActive, PowerUserActiveAt(DateTime.Now));

	internal StageDropBoxes StageDrops { get; } = new StageDropBoxes();


	internal bool AutoEnchantActive => Effects.IsActive(TimedEffect.AutoEnchant, StageLevelFreePolicy.CurrentMinuteMarker(DateTime.Now));

	private static int EntryAckDelayMs
	{
		get
		{
			if (!int.TryParse(Environment.GetEnvironmentVariable("RAKION_V925_ENTRY_ACK_DELAY_MS"), out var result) || result < 0)
			{
				return 0;
			}
			return result;
		}
	}

	private static int ActiveZonePaintDelayMs
	{
		get
		{
			if (!int.TryParse(Environment.GetEnvironmentVariable("RAKION_V925_ACTIVE_PAINT_DELAY_MS"), out var result) || result < 0)
			{
				return 900;
			}
			return result;
		}
	}

	private async Task HandleBoxUseAsync(ItemUseRequest request)
	{
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation())
		{
			SendItemUseResult(1);
			return;
		}
		try
		{
			await _storageMutationLock.WaitAsync();
			try
			{
				byte b = await _server.OpenBoxAsync(this, request.Slot, request.ItemId);
				if (b != 0)
				{
					Log.Warn("shop", "[{0}] 0xD6 caja {1} casilla {2} rechazada: estado {3}", Slot, request.ItemId, request.Slot, b);
					SendItemUseResult(b);
					return;
				}
				SetBoxItems(await _server.Db.LoadStorageItemsAsync(GameInfoId));
				SendEncryptedFrame(Shop925Writer.StorageCellCleared(request.Slot));
				SendItemUseResult(0);
				SendStorageSnapshot925();
				if (request.ItemId == 10194)
				{
					SendLuckyKeys(0);
				}
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	internal void BeginChristmasKill925(ChristmasKillReport report)
	{
		_server.OnChristmasCreatureKilled(this, report);
	}

	internal void BeginChristmasBoxClaim925()
	{
		_server.ClaimChristmasBoxAsync(this);
	}

	internal void BeginClan925(ushort opcode, byte[] data)
	{
		HandleClan925Async(opcode, data);
	}

	private async Task HandleClan925Async(ushort opcode, byte[] data)
	{
		try
		{
			foreach (byte[] item in await DispatchClan925Async(opcode, data))
			{
				SendEncryptedFrame(item);
			}
		}
		catch (Exception ex)
		{
			Log.Error("clan", "[{0}] 0x{1:X} clan: {2}", Slot, opcode, ex.Message);
		}
	}

	private async Task<IReadOnlyList<byte[]>> DispatchClan925Async(ushort opcode, byte[] data)
	{
		byte[] data2 = data;
		string name;
		switch (opcode)
		{
		case 251:
			return await _server.OpenClanPageAsync(this);
		case 252:
			Log.Info("clan", "[{0}] 0xFC cerrar página de clan{1}", Slot, IsLadder ? " (servidor Ladder)" : "");
			return One(ClanFrames.PageClosed(IsLadder ? ((byte)1) : ((byte)0)));
		case 253:
		{
			byte[] frame = ((!ClanFrames.TryReadName(data2, 0, out name) || data2.Length < 14) ? ClanFrames.NameCheck(1, "", (byte)((data2.Length >= 14) ? data2[13] : 0)) : (await _server.CheckClanNameAsync(this, name, data2[13])));
			return One(frame);
		}
		case 254:
			if (!ClanFrames.TryReadName(data2, 0, out name) || data2.Length < 17)
			{
				return One(ClanFrames.Created(1, "", default(ClanEmblem), (byte)((data2.Length >= 17) ? data2[16] : 0)));
			}
			return await WithInventoryLockAsync(() => _server.CreateClanAsync(this, name, new ClanEmblem(data2[13], data2[14], data2[15]), data2[16]));
		case 268:
			if (!ClanFrames.TryReadName(data2, 0, out name) || data2.Length < 14)
			{
				return One(ClanFrames.Renamed(1, "", 0));
			}
			return await WithInventoryLockAsync(async delegate
			{
				List<byte[]> list = new List<byte[]>();
				List<byte[]> list2 = list;
				list2.Add(await _server.UpdateClanAsync(this, data2[13], name, null));
				return list;
			});
		case 269:
			if (data2.Length < 4)
			{
				return One(ClanFrames.EmblemChanged(1, default(ClanEmblem), 0));
			}
			return await WithInventoryLockAsync(async delegate
			{
				List<byte[]> list3 = new List<byte[]>();
				List<byte[]> list4 = list3;
				list4.Add(await _server.UpdateClanAsync(this, data2[3], null, new ClanEmblem(data2[0], data2[1], data2[2])));
				return list3;
			});
		case 258:
			return One(await _server.LeaveClanAsync(this));
		case 259:
		{
			byte[] frame = ((!ClanFrames.TryReadName(data2, 0, out name)) ? ClanFrames.Kicked(1, "") : (await _server.SetClanMemberAsync(this, name, null)));
			return One(frame);
		}
		case 260:
		{
			byte[] frame = ((!ClanFrames.TryReadName(data2, 0, out name) || data2.Length < 14) ? ClanFrames.GradeSet(1, "", 0) : (await _server.SetClanMemberAsync(this, name, data2[13])));
			return One(frame);
		}
		case 261:
			return One(await _server.ClanRequestsFrameAsync(this));
		case 262:
		{
			byte[] frame = ((!ClanFrames.TryReadName(data2, 0, out name) || data2.Length < 14) ? ClanFrames.RequestDecided(3, "") : (await _server.DecideClanRequestAsync(this, name, data2[13] != 0)));
			return One(frame);
		}
		case 263:
		case 264:
		{
			bool intro = opcode == 264;
			string text;
			byte[] frame = ((!ClanFrames.TryReadText(data2, out text)) ? ClanFrames.TextSaved(intro, 1) : (await _server.SetClanTextAsync(this, intro, text)));
			return One(frame);
		}
		case 265:
			return One(await _server.ClanRankingFrameAsync((data2.Length < 4) ? 1u : BinaryPrimitives.ReadUInt32LittleEndian(data2)));
		case 266:
		{
			byte[] frame = ((!ClanFrames.TryReadName(data2, 0, out name)) ? ClanFrames.SearchResult(1, null) : (await _server.SearchClanFrameAsync(name)));
			return One(frame);
		}
		case 267:
		{
			byte[] frame = ((!ClanFrames.TryReadName(data2, 0, out name)) ? ClanFrames.Applied(3) : (await _server.ApplyToClanAsync(this, name, data2.Length >= 14 && data2[13] != 0)));
			return One(frame);
		}
		default:
			return Array.Empty<byte[]>();
		}
	}

	private static IReadOnlyList<byte[]> One(byte[] frame)
	{
		return new byte[1][] { frame };
	}

	private async Task<IReadOnlyList<byte[]>> WithInventoryLockAsync(Func<Task<List<byte[]>>> action)
	{
		await _storageMutationLock.WaitAsync();
		try
		{
			return await action();
		}
		finally
		{
			_storageMutationLock.Release();
		}
	}

	private async Task AdvanceAfterStageAsync(byte stageId)
	{
		if (await _server.AdvanceAfterStageAsync(this, stageId))
		{
			SendClassAdvanced();
		}
	}

	internal async Task AdvanceClassByGmAsync()
	{
		if (await _server.AdvanceClassByGmAsync(this))
		{
			SendClassAdvanced();
		}
		else
		{
			_server.WhisperSystem(this, "avance no aplicable (Dualist, ya avanzado o sin permiso de GM)");
		}
	}

	private void SendClassAdvanced()
	{
		SendEncryptedFrame(EffectFrames925.ClassAdvanced(1, 0, (ushort)Math.Min(PowerLevelPoint, 65535u)));
		SendStorageBalances();
		Log.Ok("level", "[{0}] 0xCF avance de clase enviado", Slot);
	}

	internal void BeginClassChange925(byte[] data)
	{
		HandleClassChange925Async(data);
	}

	private async Task HandleClassChange925Async(byte[] data)
	{
		if (!ClassChangeRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0xBD payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(ClassChangeFrames.Result(1, 0, 0, 0));
			return;
		}
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation())
		{
			SendClassChangeResult(1, request);
			return;
		}
		try
		{
			await _storageMutationLock.WaitAsync();
			try
			{
				bool flag = await _server.UseClassChangeAsync(this, request);
				if (!flag)
				{
					Log.Warn("shop", "[{0}] 0xBD Class Change char={1} clase {2} -> {3} rechazado", Slot, request.CharacterId, request.CurrentClass, request.NewClass);
				}
				SendClassChangeResult((!flag) ? ((byte)1) : ((byte)0), request);
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	private void SendClassChangeResult(byte status, ClassChangeRequest request)
	{
		SendEncryptedFrame(ClassChangeFrames.Result(status, request.ConsumableSlot, request.CurrentClass, request.NewClass));
	}

	internal void SetRowAppearance(int rowId, int appearance)
	{
		if (rowId > 0)
		{
			if (appearance > 0 && appearance <= 65535)
			{
				_appearanceByRow[rowId] = (ushort)appearance;
			}
			else
			{
				_appearanceByRow.Remove(rowId);
			}
		}
	}

	private ushort RowAppearance(int rowId)
	{
		if (!_appearanceByRow.TryGetValue(rowId, out var value))
		{
			return 0;
		}
		return value;
	}

	private int[] ActiveAppearances()
	{
		int[] array = new int[23];
		for (int i = 0; i < array.Length && i < _potionRowId.Length; i++)
		{
			if (_potionSlot[i] != 0)
			{
				array[i] = RowAppearance(_potionRowId[i]);
			}
		}
		return array;
	}

	internal void BeginCompose925(byte[] data)
	{
		HandleCompose925Async(data);
	}

	internal void BeginComposeRemove925(byte[] data)
	{
		HandleComposeRemove925Async(data);
	}

	internal void BeginExtract925(byte[] data)
	{
		HandleExtract925Async(data);
	}

	private Task HandleCompose925Async(byte[] data)
	{
		ComposeRequest request;
		return RunComposeMutationAsync(285, data, (byte[] payload) => (!ComposeRequest.TryParse(payload, out request)) ? null : ((Func<Task<ComposeOutcome>>)(() => _server.ComposeItemAsync(this, request))));
	}

	private Task HandleComposeRemove925Async(byte[] data)
	{
		ComposeRemoveRequest request;
		return RunComposeMutationAsync(330, data, (byte[] payload) => (!ComposeRemoveRequest.TryParse(payload, out request)) ? null : ((Func<Task<ComposeOutcome>>)(() => _server.RemoveComposeAsync(this, request))));
	}

	private Task HandleExtract925Async(byte[] data)
	{
		ExtractRequest request;
		return RunComposeMutationAsync(337, data, (byte[] payload) => (!ExtractRequest.TryParse(payload, out request)) ? null : ((Func<Task<ComposeOutcome>>)(() => _server.ExtractItemAsync(this, request))));
	}

	private async Task RunComposeMutationAsync(ushort opcode, byte[] data, Func<byte[], Func<Task<ComposeOutcome>>?> parse)
	{
		Func<Task<ComposeOutcome>> run = parse(data);
		if (run == null)
		{
			Log.Warn("shop", "[{0}] 0x{1:X} payload inválido ({2} B)", Slot, opcode, data.Length);
			SendEncryptedFrame(ComposeFrames.Result(opcode, 2));
			return;
		}
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation())
		{
			SendEncryptedFrame(ComposeFrames.Result(opcode, 1));
			return;
		}
		try
		{
			await _storageMutationLock.WaitAsync();
			try
			{
				ComposeOutcome composeOutcome = await run();
				if (composeOutcome.Status == 0)
				{
					SendStorageSnapshot925();
					byte[] consumedCells = composeOutcome.ConsumedCells;
					foreach (byte cell in consumedCells)
					{
						SendEncryptedFrame(Shop925Writer.StorageCellCleared(cell));
					}
				}
				else
				{
					Log.Warn("shop", "[{0}] 0x{1:X} rechazado: estado {2}", Slot, opcode, composeOutcome.Status);
				}
				SendEncryptedFrame(ComposeFrames.Result(opcode, composeOutcome.Status));
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	public bool CanExecuteGm(GmPermission permission)
	{
		return GmAuthorization.IsAllowed(Authority, _server.Config.GmEnabled, permission);
	}

	public void SetClanBadge(string name, ClanEmblem emblem)
	{
		ClanName = name;
		ClanEmblem = emblem;
	}

	public (string Name, ClanEmblem Emblem) SeatClan()
	{
		if (ClanName.Length <= 0 || !ClanEmblem.IsDrawable)
		{
			return (Name: "", Emblem: default(ClanEmblem));
		}
		return (Name: ClanName, Emblem: ClanEmblem);
	}

	private bool TryStartInventoryMutation()
	{
		return Interlocked.CompareExchange(ref _inventoryMutationInProgress, 1, 0) == 0;
	}

	private void FinishInventoryMutation()
	{
		Volatile.Write(ref _inventoryMutationInProgress, 0);
	}

	public void BeginStageRun(Guid runId, byte stageId, byte previousBestRank)
	{
		StageRunId = runId;
		ActiveStageId = stageId;
		StageRunPreviousBestRank = previousBestRank;
		StageRunCleared = false;
		StageRunCellChanges = null;
		StageDrops.Clear();
	}

	public bool MarkStageRunCleared()
	{
		if (StageRunId == Guid.Empty || ActiveStageId == 0)
		{
			return false;
		}
		StageRunCleared = true;
		return true;
	}

	public void FinishStageRun()
	{
		StageRunId = Guid.Empty;
		ActiveStageId = 0;
		StageRunPreviousBestRank = 0;
		StageRunCleared = false;
		StageRunCellChanges = null;
		StageDrops.Clear();
	}

	public ClientSession(Socket sock, ushort slot, WorldServer server)
	{
		_sock = sock;
		Slot = slot;
		_server = server;
		RemoteIp = (sock.RemoteEndPoint as IPEndPoint)?.Address.ToString() ?? "?";
		LocalAddress = (sock.LocalEndPoint as IPEndPoint)?.Address;
	}

	public void Start()
	{
		Connected = true;
		Crypto.Enable(new byte[16]
		{
			159, 42, 165, 18, 107, 190, 174, 2, 252, 193,
			232, 126, 118, 36, 213, 125
		}, 50303u);
		Log.Info("client", "[{0}] conectado de {1}", Slot, RemoteIp);
		Task.Run(() => ReceiveLoopAsync(_cts.Token));
	}

	internal long RecordKeepAlive()
	{
		long tickCount = Environment.TickCount64;
		long result = tickCount - _lastKeepAliveTick;
		_lastKeepAliveTick = tickCount;
		return result;
	}

	private async Task ReceiveLoopAsync(CancellationToken ct)
	{
		byte[] buffer = new byte[16384];
		int have = 0;
		try
		{
			_ = 1;
			try
			{
				while (!ct.IsCancellationRequested)
				{
					int num = await _sock.ReceiveAsync(new ArraySegment<byte>(buffer, have, buffer.Length - have), SocketFlags.None, ct);
					if (num <= 0)
					{
						Log.Warn("client", "[{0}] la recepción devolvió {1} (el cliente cerró la conexión)", Slot, num);
						break;
					}
					Log.Debug("client", "[{0}] RX {1} bytes", Slot, num);
					have += num;
					int consumed = 0;
					while (have - consumed >= 2)
					{
						ushort num2 = BinaryPrimitives.ReadUInt16LittleEndian(buffer.AsSpan(consumed));
						if (num2 < 4 || num2 > buffer.Length)
						{
							Log.Warn("client", "[{0}] tamaño de mensaje no válido {1}", Slot, num2);
							CloseAsync();
							return;
						}
						if (have - consumed < num2)
						{
							break;
						}
						if (num2 < 7)
						{
							Log.Warn("client", "[{0}] cabecera incompleta", Slot);
							return;
						}
						int num3 = num2 - 3;
						byte[] plain;
						if (Crypto.Enabled && num3 >= 16 && num3 % 16 == 0)
						{
							if (!Crypto.TryDecrypt(buffer.AsSpan(consumed + 3, num3), out plain))
							{
								Log.Warn("client", "[{0}] El paquete no supera la validación del cifrado; no se interpreta su contenido.", Slot);
								return;
							}
						}
						else
						{
							plain = new byte[num3];
							Array.Copy(buffer, consumed + 3, plain, 0, num3);
						}
						consumed += num2;
						if (plain.Length < 4)
						{
							Log.Warn("client", "[{0}] conteudo curto ({1}B) apos decifrar", Slot, plain.Length);
							continue;
						}
						ushort num4 = BinaryPrimitives.ReadUInt16LittleEndian(plain.AsSpan(0));
						ushort num5 = BinaryPrimitives.ReadUInt16LittleEndian(plain.AsSpan(2));
						byte[] array = new byte[plain.Length - 4];
						Array.Copy(plain, 4, array, 0, array.Length);
						if (Log.DebugEnabled)
						{
							Log.Debug("client", "[{0}] <- opcode={1:X4} seq={2} data={3}", Slot, num4, num5, Authenticated ? FormatPayloadForLog(num4, array) : $"<{array.Length}B privados>");
						}
						PacketTrace.Client(this, num4, num5, array, num2);
						await DispatchAsync(num4, num5, array);
					}
					if (consumed > 0)
					{
						Array.Copy(buffer, consumed, buffer, 0, have - consumed);
						have -= consumed;
					}
					else if (have == buffer.Length)
					{
						Log.Warn("client", "[{0}] buffer cheio sin frame — desconectando", Slot);
						break;
					}
				}
			}
			catch (OperationCanceledException)
			{
			}
			catch (SocketException ex2)
			{
				Log.Warn("client", "[{0}] socket: {1} ({2})", Slot, ex2.Message, ex2.SocketErrorCode);
			}
			catch (Exception ex3)
			{
				Log.Error("client", "[{0}] recv: {1}", Slot, ex3.Message);
			}
		}
		finally
		{
			await CloseAsync();
		}
	}

	internal static string FormatPayloadForLog(ushort opcode, byte[] data)
	{
		if (opcode == 12 || opcode == 154 || opcode == 56 || opcode == 59)
		{
			return $"<{data.Length}B redacted>";
		}
		return Convert.ToHexString(data);
	}

	private async Task DispatchAsync(ushort opcode, ushort seq, byte[] data)
	{
		if (!Connected)
		{
			return;
		}
		if (!Authenticated && opcode == 15)
		{
			RecordKeepAlive();
			Log.Debug("client", "[{0}] keepalive v925 previo al login aceptado", Slot);
			return;
		}
		if (!Authenticated && opcode == 127 && seq == 0 && data.Length == 8 && Array.TrueForAll(data, (byte value) => value == 0))
		{
			_clientSeq = 0;
			Log.Debug("client", "[{0}] reinicio de secuencia v925 recibido", Slot);
			return;
		}
		switch (opcode)
		{
		case 12:
			_clientSeq = seq;
			if (!Authenticated)
			{
				await LoginHandler.HandleAsync(_server, this, data);
				return;
			}
			Log.Debug("client", "[{0}] opcode 0x0C pos-login (in-game)", Slot);
			return;
		default:
		{
			int num = _clientSeq + 3;
			if (num > 65000)
			{
				num = 0;
			}
			if (seq != num)
			{
				Log.Warn("client", "[{0}] secuencia no válida (recibida {1}, esperado {2}) -> DISC 2", Slot, seq, num);
				Disconnect(2);
				return;
			}
			_clientSeq = seq;
			break;
		}
		case 15:
			break;
		}
		if (!TryHandle925Connection(opcode, data))
		{
			DispatchOpcode(opcode, data);
		}
	}

	private void DispatchOpcode(ushort opcode, byte[] data)
	{
		HumanMatchCapture.RecordClientFrame(this, opcode, data);
		if (!TryHandleLobbyEntry(opcode, data))
		{
			WorldHandlers.Dispatch(new HandlerContext(_server, this, opcode, new PacketReader(data), data));
		}
	}

	private byte[] EncodeOutbound(byte[] message)
	{
		return EncodeOutbound(Crypto, message);
	}

	private static byte[] EncodeOutbound(PacketCrypto crypto, byte[] message)
	{
		byte[] array = WorldCompression925.EncodeMessage(message);
		if (!crypto.Enabled)
		{
			return array;
		}
		return crypto.Encrypt(array);
	}

	public void SendLobby(byte[] payload)
	{
		byte[] array = EncodeOutbound(payload);
		int num = 2 + array.Length;
		byte[] array2 = new byte[num];
		BinaryPrimitives.WriteUInt16LittleEndian(array2.AsSpan(0), (ushort)num);
		Array.Copy(array, 0, array2, 2, array.Length);
		SendRaw(array2);
	}

	public void SendMessage(ushort msgType, byte[] data)
	{
		SendPrebuiltFieldFrame(msgType, data, BuildFieldFrame(Crypto, msgType, data));
	}

	public static void SendFieldMessageToMany(IReadOnlyList<ClientSession> targets, ushort msgType, byte[] data)
	{
		if (targets.Count == 0)
		{
			return;
		}
		byte[] frame = BuildFieldFrame(targets[0].Crypto, msgType, data);
		foreach (ClientSession target in targets)
		{
			target.SendPrebuiltFieldFrame(msgType, data, frame);
		}
	}

	private void SendPrebuiltFieldFrame(ushort msgType, byte[] data, byte[] frame)
	{
		HumanMatchCapture.RecordFieldMessage(this, msgType, data);
		Log.Debug("tx", "[{0}] FIELD msg=0x{1:X2} {2}B: {3}", Slot, msgType, data.Length + 2, "<datos privados>");
		PacketTrace.ServerField(this, msgType, data);
		SendRaw(frame);
	}

	private static byte[] BuildFieldFrame(PacketCrypto crypto, ushort msgType, byte[] data)
	{
		byte[] array = new byte[2 + data.Length];
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(0), msgType);
		Array.Copy(data, 0, array, 2, data.Length);
		byte[] array2 = EncodeOutbound(crypto, array);
		int num = array2.Length + 2;
		byte[] array3 = new byte[num];
		BinaryPrimitives.WriteUInt16LittleEndian(array3.AsSpan(0), (ushort)num);
		Array.Copy(array2, 0, array3, 2, array2.Length);
		return array3;
	}

	public void SendEncryptedFrame(byte[] plaintext)
	{
		HumanMatchCapture.RecordServerFrame(this, plaintext);
		PacketTrace.ServerLobby(this, plaintext);
		Log.Debug("tx", "[{0}] LOBBY frame {1}B: {2}", Slot, plaintext.Length, "<datos privados>");
		byte[] array = EncodeOutbound(plaintext);
		int num = array.Length + 2;
		byte[] array2 = new byte[num];
		BinaryPrimitives.WriteUInt16LittleEndian(array2.AsSpan(0), (ushort)num);
		Array.Copy(array, 0, array2, 2, array.Length);
		SendRaw(array2);
	}

	public void Disconnect(ushort reason)
	{
		DisconnectReason = reason;
		Log.Warn("client", "[{0:0000}] DISC {1:000}", Slot, reason);
		if (Connected && SlotActive)
		{
			byte[] data = SessionControlFrames.Disconnect(ConnectionLogId, reason, GameInfoId);
			try
			{
				SendMessage(4, data);
			}
			catch
			{
			}
		}
		CloseAsync();
	}

	private void SendRaw(byte[] frame)
	{
		try
		{
			lock (_sendLock)
			{
				_sock.Send(frame);
			}
		}
		catch (Exception ex)
		{
			Log.Error("client", "[{0}] send: {1}", Slot, ex.Message);
		}
	}

	public async Task CloseAsync()
	{
		if (Connected || !_cts.IsCancellationRequested)
		{
			Connected = false;
			try
			{
				_cts.Cancel();
			}
			catch
			{
			}
			try
			{
				_sock.Shutdown(SocketShutdown.Both);
			}
			catch
			{
			}
			try
			{
				_sock.Close();
			}
			catch
			{
			}
			await _server.RemoveSessionAsync(this);
		}
	}

	internal void SetRowDye(int rowId, uint color)
	{
		if (rowId > 0)
		{
			if (color != 0)
			{
				_dyeByRow[rowId] = color;
			}
			else
			{
				_dyeByRow.Remove(rowId);
			}
		}
	}

	private uint RowDye(int rowId)
	{
		if (!_dyeByRow.TryGetValue(rowId, out var value))
		{
			return 0u;
		}
		return value;
	}

	internal (int ItemId, int RowId, int Appearance) ActiveCell(byte cell)
	{
		if (cell >= _potionSlot.Length || _potionSlot[cell] == 0)
		{
			return (ItemId: 0, RowId: 0, Appearance: 0);
		}
		return (ItemId: _potionSlot[cell], RowId: _potionRowId[cell], Appearance: RowAppearance(_potionRowId[cell]));
	}

	private async Task HandleEnchantCommitAsync(byte[] data)
	{
		if (data.Length < 8 || data[3] >= 4)
		{
			Disconnect(228);
		}
		else if (!TryReplayEnchantCommit(data))
		{
			PendingEnchant pending = _pendingEnchant;
			if (pending == null || data[0] != 0 || !CommitMatches(data, pending.Selection))
			{
				_pendingEnchant = null;
				SendEnchantResult(9, data[1], data[2], data[3], data.AsSpan(4, 3));
				return;
			}
			if (!(await _server.CommitEnchantAsync(this, pending)).Success)
			{
				SendEnchantResult(9, pending.Selection);
				return;
			}
			_pendingEnchant = null;
			_lastEnchantCommit = (byte[])data.Clone();
			_lastCommittedEnchant = pending;
			_lastEnchantCommitAt = DateTime.UtcNow;
			SendEnchantResult(pending.Result, pending.Selection);
		}
	}

	internal void BeginEnchant925(byte[] data)
	{
		HandleEnchant925Async(data);
	}

	private async Task HandleEnchant925Async(byte[] data)
	{
		if (!EnchantFrames.TryParse925(data, out byte target, out byte catalyst, out byte[] materials))
		{
			SendEncryptedFrame(EnchantFrames.Status(7));
			return;
		}
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation())
		{
			SendEncryptedFrame(EnchantFrames.Status(9));
			return;
		}
		try
		{
			PendingEnchant pending = await PrepareEnchant925Async(target, catalyst, materials);
			if (pending == null)
			{
				return;
			}
			EnchantCommitResult result = await _server.CommitEnchantAsync(this, pending);
			await _storageMutationLock.WaitAsync();
			try
			{
				if (!result.Success)
				{
					SendEncryptedFrame(EnchantFrames.Status(9));
					return;
				}
				SendEncryptedFrame(EnchantFrames.Result925(pending.Result, target, catalyst, materials, BoxStorageRecord(target)));
				SendStorageSnapshot925();
				byte[][] array = EnchantFrames.ConsumedCellsCleared925(catalyst, materials);
				foreach (byte[] plaintext in array)
				{
					SendEncryptedFrame(plaintext);
				}
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	private async Task<PendingEnchant?> PrepareEnchant925Async(byte target, byte catalyst, byte[] materials)
	{
		await _storageMutationLock.WaitAsync();
		try
		{
			EnchantSelection selection = ((EnchantRules.ValidateSlots(target, catalyst, materials) == 0) ? SnapshotEnchantSelection(target, catalyst, materials) : null);
			if (selection == null)
			{
				Log.Warn("enchant", "[{0}] 0x74 rechazado: casillas objetivo {1}, catalizador {2}, joyas [{3}] sin objeto válido", Slot, target, catalyst, string.Join(",", materials));
				SendEncryptedFrame(EnchantFrames.Status(7));
				return null;
			}
			(byte, PendingEnchant) tuple = await _server.PrepareEnchantAsync(this, selection);
			if (tuple.Item2 == null)
			{
				Log.Warn("enchant", "[{0}] 0x74 rechazado: estado {1} (objetivo {2} +{3}, catalizador {4}, joyas [{5}])", Slot, tuple.Item1, selection.Target.ItemId, selection.TargetLevel, selection.Catalyst.ItemId, string.Join(",", selection.Materials.Select((EnchantItemRef material) => material.ItemId)));
				SendEncryptedFrame(EnchantFrames.Status(EnchantFrames.Status925(tuple.Item1)));
			}
			return tuple.Item2;
		}
		finally
		{
			_storageMutationLock.Release();
		}
	}

	public async Task ReplaceStorageAfterEnchantAsync(IReadOnlyList<StorageItem> storage)
	{
		await _storageMutationLock.WaitAsync();
		try
		{
			SetBoxItems(storage);
		}
		finally
		{
			_storageMutationLock.Release();
		}
	}

	private EnchantSelection? SnapshotEnchantSelection(byte target, byte catalyst, IReadOnlyList<byte> materials)
	{
		EnchantItemRef enchantItemRef = BoxItemRef(target);
		EnchantItemRef enchantItemRef2 = BoxItemRef(catalyst);
		if (enchantItemRef == null || enchantItemRef2 == null)
		{
			return null;
		}
		List<EnchantItemRef> list = new List<EnchantItemRef>(materials.Count);
		foreach (byte material in materials)
		{
			EnchantItemRef enchantItemRef3 = BoxItemRef(material);
			if (enchantItemRef3 == null)
			{
				return null;
			}
			list.Add(enchantItemRef3);
		}
		return new EnchantSelection(GameInfoId, enchantItemRef, BoxLevel[target], enchantItemRef2, list, RowGrade(enchantItemRef.RowId)?.Grade ?? 1);
	}

	private EnchantItemRef? BoxItemRef(byte slot)
	{
		if (slot >= BoxItems.Count || BoxItems[slot] == 0 || BoxRowId[slot] <= 0)
		{
			return null;
		}
		return new EnchantItemRef(slot, BoxRowId[slot], BoxItems[slot]);
	}

	private void SendEnchantPreview(PendingEnchant pending)
	{
		SendLobby(EnchantFrames.Preview(pending, (uint)GameInfoId, (uint)ActiveCharId));
	}

	private static bool CommitMatches(byte[] data, EnchantSelection selection)
	{
		if (data[1] != selection.Target.Slot || data[2] != selection.Catalyst.Slot || data[3] != selection.Materials.Count)
		{
			return false;
		}
		for (int i = 0; i < selection.Materials.Count; i++)
		{
			if (data[4 + i] != selection.Materials[i].Slot)
			{
				return false;
			}
		}
		return true;
	}

	private bool TryReplayEnchantCommit(byte[] data)
	{
		if (_lastEnchantCommit == null || _lastCommittedEnchant == null || DateTime.UtcNow - _lastEnchantCommitAt > TimeSpan.FromSeconds(30L) || !_lastEnchantCommit.SequenceEqual(data))
		{
			return false;
		}
		SendEnchantResult(_lastCommittedEnchant.Result, _lastCommittedEnchant.Selection);
		return true;
	}

	private void SendEnchantStatus(byte status)
	{
		SendLobby(EnchantFrames.Status(status));
	}

	private void SendEnchantResult(byte result, EnchantSelection selection)
	{
		Span<byte> span = stackalloc byte[selection.Materials.Count];
		for (int i = 0; i < selection.Materials.Count; i++)
		{
			span[i] = selection.Materials[i].Slot;
		}
		SendLobby(EnchantFrames.Result(result, selection.Target.Slot, selection.Catalyst.Slot, span));
	}

	private void SendEnchantResult(byte result, byte target, byte catalyst, byte count, ReadOnlySpan<byte> materials)
	{
		SendLobby(EnchantFrames.Result(result, target, catalyst, materials.Slice(0, count)));
	}

	internal void BeginInventoryBuyBag(byte[] data)
	{
		HandleEntitlementPurchaseAsync(InventoryEntitlement.Bag, data);
	}

	internal void BeginInventoryBuyCharacterSlot(byte[] data)
	{
		HandleEntitlementPurchaseAsync(InventoryEntitlement.CharacterSlot, data);
	}

	internal void BeginInventoryBuyPotionSlot()
	{
		HandlePotionSlotPurchaseAsync();
	}

	internal void BeginInventoryBuyStageRankClear()
	{
		HandleStageRankClearAsync();
	}

	internal void BeginInventoryBuyStageLevelFree()
	{
		HandleStageLevelFreeAsync();
	}

	private async Task HandleEntitlementPurchaseAsync(InventoryEntitlement entitlement, byte[] data)
	{
		if (!InventoryEntitlementPurchaseRequest.TryParse(data, out var request))
		{
			SendEntitlementResult(entitlement, new EntitlementPurchaseResult(EntitlementPurchaseStatus.Failed, 0, 0, 0));
			return;
		}
		byte b = _inventoryUiState.MutationStatus(InventoryMutationInProgress);
		if (b != 0)
		{
			SendEntitlementResult(entitlement, new EntitlementPurchaseResult((EntitlementPurchaseStatus)b, 0, 0, 0));
			return;
		}
		if (!TryStartInventoryMutation())
		{
			SendEntitlementResult(entitlement, new EntitlementPurchaseResult(EntitlementPurchaseStatus.InProgress, 0, 0, 0));
			return;
		}
		ShopBuyInProgress = true;
		try
		{
			SendEntitlementResult(entitlement, await _server.PurchaseEntitlementAsync(this, entitlement, request.UsesCoupon ? ((byte)1) : ((byte)0), (ushort)(request.UsesCoupon ? request.CouponSlot : 0)));
		}
		finally
		{
			ShopBuyInProgress = false;
			FinishInventoryMutation();
		}
	}

	private void SendEntitlementResult(InventoryEntitlement entitlement, EntitlementPurchaseResult result)
	{
		SendEncryptedFrame((entitlement == InventoryEntitlement.Bag) ? LobbyFrames.BagPurchaseAck925(result) : LobbyFrames.CharacterSlotPurchaseAck925(result));
		if (result.Status == EntitlementPurchaseStatus.Success)
		{
			SendWallet925Async();
		}
	}

	private async Task HandlePotionSlotPurchaseAsync()
	{
		byte potionSlotCount = PotionSlotCount;
		if ((potionSlotCount < 3 || potionSlotCount > 5) ? true : false)
		{
			Disconnect(213);
		}
		else
		{
			SendPotionSlotResult(await _server.PurchasePotionSlotAsync(this));
		}
	}

	private void SendPotionSlotResult(PotionSlotPurchaseResult result)
	{
		SendEncryptedFrame(LobbyFrames.PotionSlotPurchaseAck(result));
		if (result.Status == EntitlementPurchaseStatus.Success)
		{
			SendWallet925Async();
		}
	}

	private async Task HandleStageRankClearAsync()
	{
		StageRankClearResult stageRankClearResult = await _server.PurchaseStageRankClearAsync(this);
		if (stageRankClearResult.Status != 0)
		{
			Log.Info("shop", "[{0}] Stage reset rechazado: {1}", Slot, stageRankClearResult.Status);
		}
		SendStageRankClearResult(stageRankClearResult);
	}

	private void SendStageRankClearResult(StageRankClearResult result)
	{
		SendEncryptedFrame(LobbyFrames.StageRankClearAck(result));
		if (result.Status == StageEntitlementStatus.Success)
		{
			SendWallet925Async();
		}
	}

	private async Task HandleStageLevelFreeAsync()
	{
		StageLevelFreeResult stageLevelFreeResult = await _server.PurchaseStageLevelFreeAsync(this);
		SendStageLevelFreeResult(stageLevelFreeResult);
		if (stageLevelFreeResult.Status == StageEntitlementStatus.Success)
		{
			SendWallet925Async();
		}
	}

	private Task HandleStageLevelFreeUseAsync(ItemUseRequest request)
	{
		return RunStorageMutationAsync(async delegate
		{
			StageLevelFreeResult result = await _server.UseStageLevelFreeItemAsync(this, request.Slot, request.ItemId);
			if (result.Status == StageEntitlementStatus.Failed)
			{
				SendItemUseResult(1);
			}
			else
			{
				if (result.Status == StageEntitlementStatus.Success)
				{
					await ClearConsumedCellAsync(request.Slot);
				}
				SendStageLevelFreeResult(result);
				SendItemUseResult(0);
			}
		}, delegate
		{
			SendItemUseResult(1);
		});
	}

	private void SendStageLevelFreeResult(StageLevelFreeResult result)
	{
		SendEncryptedFrame(LobbyFrames.StageLevelFreeAck(result));
	}

	internal async Task SendEventBlock2Async(bool lobbyEntry)
	{
		_ = 2;
		try
		{
			DateTime now = DateTime.Now;
			PlayRewardConfig playReward = _server.PlayReward;
			bool flag = playReward.Switch.IsOn(now);
			PlayRewardState state = default(PlayRewardState);
			if (flag)
			{
				PlayRewardState? playRewardState = await _server.Db.ReadPlayRewardAsync(GameInfoId, Today);
				int num;
				if (playRewardState.HasValue)
				{
					state = playRewardState.GetValueOrDefault();
					num = 1;
				}
				else
				{
					num = 0;
				}
				flag = (byte)num != 0;
			}
			if (flag)
			{
				SendEncryptedFrame(EventBlock2Frames925.PlayReward(state, playReward, given: false, 0));
			}
			AttendanceConfig attendance = _server.Attendance;
			flag = lobbyEntry && attendance.Switch.IsOn(now);
			(AttendanceState State, int Slot) stamp = default((AttendanceState State, int Slot));
			if (flag)
			{
				(AttendanceState, int)? tuple = await _server.Db.StampAttendanceAsync(GameInfoId, attendance, Today);
				int num2;
				if (tuple.HasValue)
				{
					stamp = tuple.GetValueOrDefault();
					num2 = ((stamp.Slot >= 0) ? 1 : 0);
				}
				else
				{
					num2 = 0;
				}
				flag = (byte)num2 != 0;
			}
			if (flag)
			{
				SendEncryptedFrame(EventBlock2Frames925.Attendance(stamp.State.Stamps, attendance.Gifts));
				Log.Ok("event", "[{0}] {1}: asistencia {2}/{3} (ciclo {4}), regalo {5} al correo", Slot, CharName, stamp.State.Stamps, 8, attendance.Cycle, EventBlock2Rules.GiftFor(attendance, stamp.Slot));
			}
			if (_server.SpecialDiscount.Switch.IsOn(now))
			{
				await SendSpecialDiscount925Async();
			}
			else if (!lobbyEntry)
			{
				SendEncryptedFrame(EventBlock2Frames925.SpecialDiscount(0, 0));
			}
			SaleEventConfig saleEvent = _server.SaleEvent;
			bool flag2 = saleEvent.Switch.IsOn(now);
			if (flag2 || !lobbyEntry)
			{
				SendEncryptedFrame(EventBlock2Frames925.SaleEvent(saleEvent, flag2));
			}
		}
		catch (Exception ex)
		{
			Log.Warn("event", "[{0}] eventos del bloque 2 al lobby: {1}", Slot, ex.Message);
		}
	}

	internal async Task OnRoundFinished925Async()
	{
		_ = 1;
		try
		{
			PlayRewardConfig playReward = _server.PlayReward;
			bool flag = playReward.Switch.IsOn(DateTime.Now);
			(PlayRewardState State, int Gift) advanced = default((PlayRewardState State, int Gift));
			if (flag)
			{
				(PlayRewardState, int)? tuple = await _server.Db.AdvancePlayRewardAsync(GameInfoId, playReward, Today);
				int num;
				if (tuple.HasValue)
				{
					advanced = tuple.GetValueOrDefault();
					num = 1;
				}
				else
				{
					num = 0;
				}
				flag = (byte)num != 0;
			}
			if (flag)
			{
				SendEncryptedFrame(EventBlock2Frames925.PlayReward(advanced.State, playReward, advanced.Gift > 0, 0));
				if (advanced.Gift > 0)
				{
					Log.Ok("event", "[{0}] {1}: play reward {2}/{3} del día, regalo {4} al correo", Slot, CharName, advanced.State.Given, playReward.DailyMax, advanced.Gift);
				}
			}
			int num2 = await _server.RollGoldLotteryAsync(this);
			if (num2 > 0)
			{
				SendEncryptedFrame(RCashFrames.GoldWonFrame((uint)num2));
				SendStorageBalances();
			}
		}
		catch (Exception ex)
		{
			Log.Warn("event", "[{0}] fin de ronda (bloque 2): {1}", Slot, ex.Message);
		}
	}

	internal async Task SendSpecialDiscount925Async()
	{
		int limit = _server.SpecialDiscount.DailyLimit;
		int valueOrDefault = (await _server.Db.SpecialDiscountBoughtAsync(GameInfoId, Today)).GetValueOrDefault(limit);
		SendEncryptedFrame(EventBlock2Frames925.SpecialDiscount(valueOrDefault, limit));
	}

	private async Task<int?> ReserveSpecialDiscount925Async(int itemId, bool paysGold)
	{
		int? price = _server.SpecialDiscountPrice(itemId, paysGold);
		if (!price.HasValue)
		{
			Log.Warn("shop", "[{0}] 0x2E descuento especial rechazado: objeto {1} moneda={2} (evento apagado o fuera de la lista)", Slot, itemId, paysGold ? "oro" : "cash");
			return null;
		}
		if (!(await _server.Db.ReserveSpecialDiscountAsync(GameInfoId, Today, _server.SpecialDiscount.DailyLimit, 1)).HasValue)
		{
			Log.Warn("shop", "[{0}] 0x2E descuento especial rechazado: límite diario alcanzado", Slot);
			await SendSpecialDiscount925Async();
			return null;
		}
		return price;
	}

	private async Task ReleaseSpecialDiscount925Async()
	{
		await _server.Db.ReserveSpecialDiscountAsync(GameInfoId, Today, int.MaxValue, -1);
		await SendSpecialDiscount925Async();
	}

	internal void RefreshWallet925()
	{
		SendStorageBalances();
	}

	internal async Task SendEventBlock3Async(bool lobbyEntry)
	{
		if (GameInfoId <= 0)
		{
			return;
		}
		try
		{
			DateTime now = DateTime.Now;
			if (lobbyEntry)
			{
				await _server.SettleCashReturnIfDueAsync();
				CashReturnConfig cashReturn = _server.CashReturn;
				if (!_cashReturnSent && EventBlock3Rules.CashReturnShown(cashReturn, now))
				{
					DateTime? end = cashReturn.End;
					if (end.HasValue)
					{
						DateTime valueOrDefault = end.GetValueOrDefault();
						_cashReturnSent = true;
						SendEncryptedFrame(EventBlock3Frames925.CashReturn(LimitedSaleRules.EndMarker(valueOrDefault), EventBlock3Rules.DurationMinutes(cashReturn)));
						bool flag = EventBlock3Rules.CashReturnRunning(cashReturn, now);
						long spent = default(long);
						if (flag)
						{
							long? num = await _server.Db.CashReturnSpentAsync(cashReturn.Cycle, GameInfoId);
							int num2;
							if (num.HasValue)
							{
								spent = num.GetValueOrDefault();
								num2 = 1;
							}
							else
							{
								num2 = 0;
							}
							flag = (byte)num2 != 0;
						}
						if (flag)
						{
							SendEncryptedFrame(EventBlock3Frames925.CashUsed(spent));
						}
					}
				}
			}
			if (!lobbyEntry)
			{
				await SendEnchant20NoticeAsync();
			}
			if (lobbyEntry)
			{
				await SendPremiumPacks925Async(now);
			}
		}
		catch (Exception ex)
		{
			Log.Warn("event", "[{0}] eventos del bloque 3 al lobby: {1}", Slot, ex.Message);
		}
	}

	internal async Task OnLobbyReachedAsync()
	{
		_lobbyReached = true;
		try
		{
			await Task.Delay(2500);
			await SendEnchant20NoticeAsync();
		}
		catch (Exception ex)
		{
			Log.Warn("event", "[{0}] encantar +20 al lobby: {1}", Slot, ex.Message);
		}
	}

	internal void MarkEnchant20Pending()
	{
		_enchant20Pending = true;
	}

	internal async Task FlushEnchant20Async()
	{
		try
		{
			await SendEnchant20NoticeAsync();
		}
		catch (Exception ex)
		{
			Log.Warn("event", "[{0}] encantar +20 pendiente: {1}", Slot, ex.Message);
		}
	}

	private async Task SendEnchant20NoticeAsync()
	{
		if (_lobbyReached && GameInfoId > 0 && Authenticated && SlotActive)
		{
			_enchant20Pending = false;
			DateTime now = DateTime.Now;
			Enchant20Config enchant = _server.Enchant20;
			uint eventEnd = (enchant.Switch.IsOn(now) ? LimitedSaleRules.EndMarker(EventBlock3Rules.SwitchEnd(enchant.Switch, now, Enchant20Horizon)) : 0u);
			uint num = Enchant20Rules.LobbyExpiry(await _server.Db.LoadEnchant20Async(GameInfoId), eventEnd, StageLevelFreePolicy.CurrentMinuteMarker(now));
			if (num != 0 && num > _enchant20SentUntil)
			{
				_enchant20SentUntil = num;
				SendEncryptedFrame(EventBlock3Frames925.Enchant20(num));
				Log.Ok("event", "[{0}] {1}: encantar +20 vigente (marcador {2}){3}", Slot, CharName, num, (eventEnd != 0) ? ", evento" : "");
			}
		}
	}

	internal void OnEnchant20Used(uint expiry)
	{
		if (_lobbyReached)
		{
			_enchant20SentUntil = Math.Max(_enchant20SentUntil, expiry);
			SendEncryptedFrame(EventBlock3Frames925.Enchant20(expiry));
		}
	}

	private async Task SendPremiumPacks925Async(DateTime now)
	{
		PremiumPackConfig config = _server.PremiumPack;
		bool on = config.Switch.IsOn(now);
		if (_premiumPacksSent && !on)
		{
			return;
		}
		IReadOnlyList<(int, DateTime, int)> readOnlyList = await _server.Db.PremiumPacksAsync(GameInfoId);
		if (readOnlyList == null || readOnlyList.Count <= 0)
		{
			return;
		}
		foreach (var item in readOnlyList)
		{
			var (packId, dateTime, lastDay) = item;
			if (!_premiumPacksSent && packId >= 0 && packId <= 4)
			{
				SendEncryptedFrame(EventBlock3Frames925.PremiumPack(0, packId, LimitedSaleRules.EndMarker(dateTime)));
			}
			if (on)
			{
				PremiumPackDefinition premiumPackDefinition = config.Packs.FirstOrDefault((PremiumPackDefinition p) => p.Id == packId);
				if ((object)premiumPackDefinition != null && EventBlock3Rules.PremiumDeliveryDue(premiumPackDefinition, dateTime, lastDay, Today, now) && (await _server.Db.DeliverPremiumPackDailyAsync(GameInfoId, premiumPackDefinition, Today)).GetValueOrDefault())
				{
					Log.Ok("event", "[{0}] {1}: premium pack {2}, regalos del día al correo", Slot, CharName, packId);
				}
			}
		}
		_premiumPacksSent = true;
	}

	internal async Task OnPurchase925Async(bool paysGold, int paid)
	{
		if (GameInfoId <= 0)
		{
			return;
		}
		try
		{
			DateTime now = DateTime.Now;
			bool flag;
			if (!paysGold && paid > 0)
			{
				CashReturnConfig cashReturn = _server.CashReturn;
				flag = EventBlock3Rules.CashReturnRunning(cashReturn, now);
				long total = default(long);
				if (flag)
				{
					long? num = await _server.Db.AddCashReturnSpendAsync(cashReturn.Cycle, GameInfoId, UserId, CharName, paid);
					int num2;
					if (num.HasValue)
					{
						total = num.GetValueOrDefault();
						num2 = 1;
					}
					else
					{
						num2 = 0;
					}
					flag = (byte)num2 != 0;
				}
				if (flag)
				{
					SendEncryptedFrame(EventBlock3Frames925.CashUsed(total));
				}
				CashSpendConfig cashSpend = _server.CashSpend;
				flag = cashSpend.Switch.IsOn(now);
				IReadOnlyList<int> gifts = default(IReadOnlyList<int>);
				if (flag)
				{
					gifts = await _server.Db.AddCashSpendAsync(cashSpend, GameInfoId, UserId, CharName, paid);
					flag = gifts != null;
				}
				if (flag)
				{
					foreach (int item in gifts)
					{
						SendEncryptedFrame(EventBlock3Frames925.CashGoal(item));
						Log.Ok("event", "[{0}] {1}: meta de consumo de cash, regalo {2} al correo", Slot, CharName, item);
					}
				}
			}
			NthPurchaseConfig nth = _server.NthPurchase;
			flag = nth.Switch.IsOn(now) && (!nth.CashOnly || !paysGold);
			(long Count, bool Won) win = default((long Count, bool Won));
			if (flag)
			{
				(long, bool)? tuple = await _server.Db.CountNthPurchaseAsync(nth, GameInfoId);
				int num3;
				if (tuple.HasValue)
				{
					win = tuple.GetValueOrDefault();
					num3 = (win.Won ? 1 : 0);
				}
				else
				{
					num3 = 0;
				}
				flag = (byte)num3 != 0;
			}
			if (flag)
			{
				SendEncryptedFrame(EventBlock3Frames925.NthWinner(win.Count));
				_server.BroadcastNthPurchase(this, win.Count);
				Log.Ok("event", "[{0}] {1} ganó la compra {2} (ciclo {3}), regalo {4} al correo", Slot, CharName, win.Count, nth.Cycle, nth.Gift);
			}
		}
		catch (Exception ex)
		{
			Log.Warn("event", "[{0}] compra (bloque 3): {1}", Slot, ex.Message);
		}
	}

	internal void BeginCashRanking925()
	{
		HandleCashRankingAsync(winners: false);
	}

	internal void BeginCashWinners925()
	{
		HandleCashRankingAsync(winners: true);
	}

	private async Task HandleCashRankingAsync(bool winners)
	{
		_ = 2;
		try
		{
			CashReturnConfig config = _server.CashReturn;
			IReadOnlyList<CashRankEntry> entries = Array.Empty<CashRankEntry>();
			if (winners)
			{
				await _server.SettleCashReturnIfDueAsync();
				if (config.Switch.Active)
				{
					entries = (await _server.Db.LastCashReturnWinnersAsync()) ?? Array.Empty<CashRankEntry>();
				}
			}
			else if (EventBlock3Rules.CashReturnRunning(config, DateTime.Now))
			{
				entries = (await _server.Db.CashReturnRankingAsync(config.Cycle, config.RankingSize)) ?? Array.Empty<CashRankEntry>();
			}
			SendEncryptedFrame(EventBlock3Frames925.CashRanking((ushort)(winners ? 246 : 245), entries));
		}
		catch (Exception ex)
		{
			Log.Warn("event", "[{0}] 0x{1:X2} devolución de cash: {2}", Slot, winners ? 246 : 245, ex.Message);
		}
	}

	internal void BeginPremiumPack925(byte[] data)
	{
		HandlePremiumPackAsync(data);
	}

	private async Task HandlePremiumPackAsync(byte[] data)
	{
		int num = ((data.Length >= 3) ? BinaryPrimitives.ReadUInt16LittleEndian(data) : 0);
		int packId = ((data.Length >= 3) ? data[2] : (-1));
		if (Interlocked.Exchange(ref _premiumPackBusy, 1) == 1)
		{
			SendEncryptedFrame(EventBlock3Frames925.PremiumPack(2, Math.Max(packId, 0), 0u));
			return;
		}
		try
		{
			PremiumPackConfig premiumPack = _server.PremiumPack;
			PremiumPackDefinition pack = (premiumPack.Switch.IsOn(DateTime.Now) ? EventBlock3Rules.FindPack(premiumPack, packId, num) : null);
			ItemDef itemDef = ((pack != null) ? _server.FindItemDef(num) : null);
			if (!(pack == null) && itemDef != null)
			{
				int? num2 = StorageEconomyRules.PurchasePrice(itemDef, payGold: false);
				if (num2.HasValue)
				{
					int price = num2.GetValueOrDefault();
					var (b, dateTime) = await _server.Db.BuyPremiumPackAsync(GameInfoId, UserId, pack, price, Today);
					SendEncryptedFrame(EventBlock3Frames925.PremiumPack(b, pack.Id, (b == 0) ? LimitedSaleRules.EndMarker(dateTime) : 0u));
					if (b == 0)
					{
						Log.Ok("event", "[{0}] {1} compró el premium pack {2} ({3} cash) hasta {4:yyyy-MM-dd HH:mm}", Slot, CharName, pack.Id, price, dateTime);
						SendStorageBalances();
						await OnPurchase925Async(paysGold: false, price);
					}
					return;
				}
			}
			Log.Warn("event", "[{0}] 0x163 premium pack rechazado: objeto {1} id {2} (evento apagado o fuera de la lista)", Slot, num, packId);
			SendEncryptedFrame(EventBlock3Frames925.PremiumPack(5, Math.Max(packId, 0), 0u));
		}
		catch (Exception ex)
		{
			Log.Warn("event", "[{0}] 0x163 premium pack: {1}", Slot, ex.Message);
			SendEncryptedFrame(EventBlock3Frames925.PremiumPack(1, Math.Max(packId, 0), 0u));
		}
		finally
		{
			Volatile.Write(ref _premiumPackBusy, 0);
		}
	}

	internal void BeginEventShopBuy925(byte[] data)
	{
		HandleEventShopBuyAsync(data);
	}

	internal void BeginEventShopCounter925(byte[] data)
	{
		HandleEventShopCounterAsync(data);
	}

	private async Task OpenEventPointBagAsync(byte cell, int itemId)
	{
		var (result, earned) = await _server.RedeemEventPointBagAsync(this, cell, itemId);
		if (!result.Success)
		{
			Log.Warn("shop", "[{0}] 0xD6 bolsa de puntos {1} casilla {2} rechazada", Slot, itemId, cell);
			SendItemUseResult(1);
		}
		else
		{
			SetBoxItems(await _server.Db.LoadStorageItemsAsync(GameInfoId));
			SendEncryptedFrame(EventPointFrames925.BagOpened(cell, checked((uint)earned), result.Value));
		}
	}

	private async Task HandleEventShopBuyAsync(byte[] data)
	{
		if (!EventShopRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0x89 payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(EventPointFrames925.ShopResult(2, 0u));
			return;
		}
		await RunStorageMutationAsync(async delegate
		{
			EventShopResult eventShopResult = await _server.BuyEventShopItemAsync(this, request.ItemId);
			if (eventShopResult.Status == StorageMutationStatus.Success)
			{
				SendStorageSnapshot925();
			}
			else
			{
				Log.Warn("shop", "[{0}] 0x89 objeto {1}: {2}", Slot, request.ItemId, eventShopResult.Status);
			}
			SendEncryptedFrame(EventPointFrames925.ShopResult(ShopStatusOf(eventShopResult.Status), eventShopResult.Balance));
		}, delegate
		{
			SendEncryptedFrame(EventPointFrames925.ShopResult(1, 0u));
		});
	}

	internal void BeginClanShopBuy925(byte[] data)
	{
		HandleClanShopBuyAsync(data);
	}

	private async Task HandleClanShopBuyAsync(byte[] data)
	{
		if (!EventShopRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0x126 payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(ClanFrames.ShopResult(1));
			return;
		}
		await RunStorageMutationAsync(async delegate
		{
			EventShopResult eventShopResult = await _server.BuyClanShopItemAsync(this, request.ItemId);
			if (eventShopResult.Status == StorageMutationStatus.Success)
			{
				SendStorageSnapshot925();
				SendEncryptedFrame(ClanFrames.MemberPoints(eventShopResult.Balance));
			}
			else
			{
				Log.Warn("shop", "[{0}] 0x126 objeto {1}: {2}", Slot, request.ItemId, eventShopResult.Status);
			}
			SendEncryptedFrame(ClanFrames.ShopResult(ClanShopRules.StatusOf(eventShopResult.Status)));
		}, delegate
		{
			SendEncryptedFrame(ClanFrames.ShopResult(1));
		});
	}

	private async Task HandleEventShopCounterAsync(byte[] data)
	{
		if (!EventShopRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0x15A payload inválido ({1} B)", Slot, data.Length);
			return;
		}
		EventShopResult eventShopResult = await _server.BuyEventLuckyKeyAsync(this, request.ItemId);
		if (eventShopResult.Status != 0)
		{
			Log.Warn("shop", "[{0}] 0x15A objeto {1}: {2}", Slot, request.ItemId, eventShopResult.Status);
			SendEncryptedFrame(EventPointFrames925.Balance(await _server.Db.LoadEventPointsAsync(GameInfoId)));
		}
		else
		{
			SendEncryptedFrame(EventPointFrames925.Balance(eventShopResult.Balance));
			SendLuckyKeys(3);
		}
	}

	private async Task AwardStageEventPointsAsync(int stageId)
	{
		uint points = StageEventPointRules.PointsFor(PowerUserActiveAt(DateTime.Now));
		uint? num = await _server.Db.AddEventPointsAsync(GameInfoId, points);
		if (num.HasValue)
		{
			SendEncryptedFrame(EventPointFrames925.Balance(num.Value));
			Log.Ok("stage", "[{0}] stage {1}: +{2} puntos de evento -> {3}", Slot, stageId, points, num.Value);
		}
	}

	private static byte ShopStatusOf(StorageMutationStatus status)
	{
		return status switch
		{
			StorageMutationStatus.Success => 0, 
			StorageMutationStatus.InsufficientFunds => 3, 
			StorageMutationStatus.NoSpace => 4, 
			_ => 2, 
		};
	}

	private void SendEventSwitches925()
	{
		if (_server.HotTimeActive(DateTime.Now))
		{
			SendEncryptedFrame(EventSwitchFrames925.HotTime(on: true));
		}
	}

	internal void ResendEventSwitches925(bool hotTime)
	{
		SendEncryptedFrame(LimitedSaleFrames.EventConfig(_server.CurrentEventFlags()));
		SendEncryptedFrame(EventSwitchFrames925.HotTime(hotTime));
	}

	internal void BeginReferrerRegister925(byte[] data)
	{
		HandleReferrerRegisterAsync(data);
	}

	private async Task HandleReferrerRegisterAsync(byte[] data)
	{
		byte code = 2;
		try
		{
			string text = EventSwitchRules.ReferrerName(data);
			if (text == null)
			{
				Log.Debug("event", "[{0}] 0x82 corto ({1} B)", Slot, data.Length);
			}
			else
			{
				code = await _server.RegisterReferrerAsync(this, text);
			}
		}
		catch (Exception ex)
		{
			Log.Warn("event", "[{0}] registro de recomendador: {1}", Slot, ex.Message);
		}
		finally
		{
			SendEncryptedFrame(EventSwitchFrames925.ReferrerResult(code));
		}
	}

	internal void BeginFieldExit()
	{
		_server.LeaveField(this);
		InField = true;
		FieldSecondary = true;
		SecondActive = true;
		Status = 2;
		_server.SendChannelState(this, includeSelfPresence: true);
		SendCurrentRoomList();
		Log.Ok("lobby", "[{0}] 0x3A FieldExit -> lista de games (Status=2)", Slot);
	}

	internal void BeginFieldGameRoundStartPk()
	{
		BeginFieldGameRoundStart();
		Field field = _server.GetField(FieldId);
		if (field != null)
		{
			ushort num = ((field.Phase == MatchPhase.Playing) ? field.RemainingSec() : ((ushort)(field.RoundDurationSec + 3)));
			SendMessage(164, new byte[2]
			{
				(byte)num,
				(byte)(num >> 8)
			});
		}
	}

	internal void BeginFieldGameRoundStart()
	{
		Field field = _server.GetField(FieldId);
		if (field != null)
		{
			_server.NotifyPlayerReady(field, this);
			Log.Info("lobby", "[{0}] 0x48 cliente listo (field={1}, seat={2})", Slot, field.Id, FieldSeat);
		}
	}

	internal void BeginGachaDraw925(byte[] data)
	{
		HandleGachaDraw925Async(data);
	}

	internal void BeginGachaPreview925(byte[] data)
	{
		HandleGachaPreview925Async(data);
	}

	private void ClearGachaRound()
	{
		Gacha = null;
	}

	private async Task SendGachaTicketsAsync()
	{
		GachaTickets gachaTickets = await _server.Db.LoadGachaTicketsAsync(GameInfoId);
		SendEncryptedFrame(GachaFrames.Tickets(notify: false, gachaTickets.First, gachaTickets.Second, 0));
	}

	private async Task HandleGachaDraw925Async(byte[] data)
	{
		if (!GachaDrawRequest.TryParse(data, out var request))
		{
			Log.Warn("gacha", "[{0}] 0x14E payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(GachaFrames.DrawResult(1, 0));
			return;
		}
		await _storageMutationLock.WaitAsync();
		try
		{
			GachaOutcome gachaOutcome = await _server.DrawGachaAsync(this, request);
			if (gachaOutcome.Status != 0)
			{
				Log.Warn("gacha", "[{0}] 0x14E objeto {1} redraw={2} ticket={3} rechazado: estado {4}", Slot, request.ChosenItemId, request.Redraw, request.UseTicket, gachaOutcome.Status);
				SendEncryptedFrame(GachaFrames.DrawResult(gachaOutcome.Status, 0));
				return;
			}
			Log.Info("gacha", "[{0}] 0x14E objeto {1} redraw={2}: premio {3} entre [{4}]", Slot, request.ChosenItemId, request.Redraw, gachaOutcome.Prize, string.Join(",", gachaOutcome.Fillers));
			SendEncryptedFrame(GachaFrames.DrawResult(0, checked((ushort)gachaOutcome.Prize), gachaOutcome.Fillers));
			if (request.UseTicket)
			{
				await SendGachaTicketsAsync();
			}
			else
			{
				SendStorageBalances();
			}
		}
		finally
		{
			_storageMutationLock.Release();
		}
	}

	private async Task HandleGachaPreview925Async(byte[] data)
	{
		if (data.Length < 2)
		{
			SendEncryptedFrame(GachaFrames.PreviewResult(1));
			return;
		}
		ushort chosen = BinaryPrimitives.ReadUInt16LittleEndian(data);
		await _storageMutationLock.WaitAsync();
		try
		{
			GachaOutcome gachaOutcome = await _server.PreviewGachaAsync(this, chosen);
			if (gachaOutcome.Status != 0)
			{
				Log.Warn("gacha", "[{0}] 0x14F objeto {1} rechazado: estado {2}", Slot, chosen, gachaOutcome.Status);
				SendEncryptedFrame(GachaFrames.PreviewResult(gachaOutcome.Status));
			}
			else
			{
				SendEncryptedFrame(GachaFrames.PreviewResult(0, gachaOutcome.Fillers));
				SendStorageBalances();
			}
		}
		finally
		{
			_storageMutationLock.Release();
		}
	}

	private async Task HandleGachaTicketUseAsync(ItemUseRequest request)
	{
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation())
		{
			SendItemUseResult(1);
			return;
		}
		try
		{
			await _storageMutationLock.WaitAsync();
			try
			{
				GachaTickets? gachaTickets = await _server.RedeemGachaTicketAsync(this, request.Slot, request.ItemId);
				if (gachaTickets.HasValue)
				{
					(bool, int)? tuple = GachaRules.Ticket(request.ItemId);
					if (tuple.HasValue)
					{
						(bool, int) valueOrDefault = tuple.GetValueOrDefault();
						SendEncryptedFrame(Shop925Writer.StorageCellCleared(request.Slot));
						SendItemUseResult(0);
						SendEncryptedFrame(GachaFrames.Tickets(notify: true, gachaTickets.Value.First, gachaTickets.Value.Second, (byte)((!valueOrDefault.Item1) ? 1 : 2), (!valueOrDefault.Item1) ? valueOrDefault.Item2 : 0, valueOrDefault.Item1 ? valueOrDefault.Item2 : 0));
						return;
					}
				}
				Log.Warn("gacha", "[{0}] 0xD6 ticket {1} casilla {2} rechazado", Slot, request.ItemId, request.Slot);
				SendItemUseResult(1);
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	public IReadOnlyList<GamePointCellState> GetGamePointCellStates()
	{
		IReadOnlyList<EquippedCellState> equippedCellStates = GetEquippedCellStates();
		GamePointCellState[] array = new GamePointCellState[3];
		for (int i = 0; i < array.Length; i++)
		{
			EquippedCellState equippedCellState = equippedCellStates[i];
			array[i] = new GamePointCellState(equippedCellState.ItemHandle, equippedCellState.Level, (uint)Math.Clamp(equippedCellState.Exp, 0L, 4294967295L));
		}
		return array;
	}

	public IReadOnlyList<EquippedCellState> GetEquippedCellStates()
	{
		EquippedCellState[] array = new EquippedCellState[3];
		byte b = 14;
		for (int i = 0; i < array.Length; i++)
		{
			byte b2 = (byte)(b + i);
			UserItem userItem = FindActiveItem(_potionRowId[b2]);
			array[i] = ((userItem == null) ? new EquippedCellState(b2, 0, 0, 0u, 0, 0L) : new EquippedCellState(b2, userItem.Id, userItem.ItemId, checked((uint)Math.Max(0, userItem.ItemSn)), userItem.Level, userItem.Exp));
		}
		return array;
	}

	public void ApplyCellProgression(IReadOnlyList<CellProgressionChange> changes)
	{
		foreach (CellProgressionChange change in changes)
		{
			if (change.After.RowId > 0)
			{
				UserItem userItem = FindActiveItem(change.After.RowId);
				if (userItem != null)
				{
					userItem.Level = change.After.Level;
					userItem.Exp = change.After.Exp;
					_potionLevel[change.After.Slot] = change.After.Level;
				}
			}
		}
	}

	internal int CreatureWireExp(int itemId, int rowId)
	{
		if (!RecordLevel925.IsCreature(itemId))
		{
			return 0;
		}
		long value;
		return (int)Math.Clamp(FindActiveItem(rowId)?.Exp ?? (_boxExpByRow.TryGetValue(rowId, out value) ? value : 0), 0L, 2147483647L);
	}

	private void SetBoxRowExp(int rowId, long exp)
	{
		if (rowId > 0)
		{
			if (exp > 0)
			{
				_boxExpByRow[rowId] = exp;
			}
			else
			{
				_boxExpByRow.Remove(rowId);
			}
		}
	}

	internal void RefreshActiveItems(IReadOnlyList<UserItem> reloaded)
	{
		List<UserItem> list = new List<UserItem>(reloaded);
		HashSet<int> hashSet = new HashSet<int>();
		foreach (UserItem item in reloaded)
		{
			hashSet.Add(item.Id);
		}
		foreach (UserItem item2 in Items)
		{
			SetBoxRowExp(item2.Id, item2.Exp);
			if (!hashSet.Contains(item2.Id) && Array.IndexOf(_potionRowId, item2.Id) >= 0)
			{
				list.Add(item2);
			}
		}
		Items = list;
	}

	private int[] ActiveWireCounts()
	{
		int[] array = (int[])_potionCount.Clone();
		for (int i = 0; i < array.Length; i++)
		{
			if (RecordLevel925.IsCreature(_potionSlot[i]))
			{
				array[i] = CreatureWireExp(_potionSlot[i], _potionRowId[i]);
			}
		}
		return array;
	}

	public void SendCellLevels925()
	{
		if (FieldSeat < 20)
		{
			IReadOnlyList<EquippedCellState> equippedCellStates = GetEquippedCellStates();
			Span<byte> span = stackalloc byte[3];
			for (int i = 0; i < span.Length; i++)
			{
				span[i] = (byte)((equippedCellStates[i].RowId > 0) ? equippedCellStates[i].Level : 0);
			}
			SendEncryptedFrame(CellLevelFrames925.Levels(FieldSeat, CharLevel, span));
		}
	}

	private UserItem? FindActiveItem(int rowId)
	{
		if (rowId <= 0)
		{
			return null;
		}
		foreach (UserItem item in Items)
		{
			if (item.Id == rowId)
			{
				return item;
			}
		}
		return null;
	}

	internal void LoadRowGrades(IReadOnlyDictionary<int, ItemGrade> grades)
	{
		_gradeByRow.Clear();
		foreach (var (rowId, grade) in grades)
		{
			SetRowGrade(rowId, grade);
		}
	}

	internal void SetRowGrade(int rowId, ItemGrade grade)
	{
		if (rowId > 0)
		{
			if (grade.IsDefault)
			{
				_gradeByRow.Remove(rowId);
			}
			else
			{
				_gradeByRow[rowId] = grade;
			}
		}
	}

	internal ItemGrade? RowGrade(int rowId)
	{
		if (!_gradeByRow.TryGetValue(rowId, out ItemGrade value))
		{
			return null;
		}
		return value;
	}

	internal void BeginGradeUp925(byte[] data)
	{
		HandleGradeUp925Async(data);
	}

	private async Task HandleGradeUp925Async(byte[] data)
	{
		if (!GradeUpRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0xCC payload inválido ({1} B)", Slot, data.Length);
			return;
		}
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation())
		{
			SendEncryptedFrame(GradeUpFrames.Result(3, request, ItemGrade.Default, Array.Empty<byte>()));
			return;
		}
		try
		{
			await _storageMutationLock.WaitAsync();
			try
			{
				GradeUpOutcome gradeUpOutcome = await _server.ApplyGradeUpAsync(this, request);
				SendEncryptedFrame(GradeUpFrames.Result(gradeUpOutcome.Result, request, gradeUpOutcome.Grade, gradeUpOutcome.AddedOptions));
				if (gradeUpOutcome.Consumed)
				{
					SendStorageSnapshot925();
					SendEncryptedFrame(Shop925Writer.StorageCellCleared(request.ToolCell));
				}
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	internal void HandleInventoryEnter()
	{
		byte b = _inventoryUiState.Open(InventoryMutationInProgress);
		if (b != 0)
		{
			SendEncryptedFrame(BuildInventoryEnterAck(b));
			return;
		}
		SendStorageBalances();
		SendEncryptedFrame(BuildInventoryEnterAck(0));
		Log.Ok("shop", "[{0}] 0x2c InventoryEnter (serverTime={1})", Slot, ServerTimeMarker);
		SendStorageSnapshot925();
		_activeZonePaintPending = true;
	}

	private byte[] BuildInventoryEnterAck(byte status)
	{
		return CharacterSelect925Writer.BuildInventory(status, UserId, Fingerprint925, ServerTimeMarker);
	}

	internal bool PrimeCharSelectInventory925()
	{
		if (ActiveCharId > 0 || InField)
		{
			return false;
		}
		SendEncryptedFrame(BuildInventoryEnterAck(0));
		SendStorageSnapshot925();
		_activeZonePaintPending = true;
		_charSelectInventoryPrimed = true;
		Log.Ok("login", "[{0}] 0x2c de entrada al char-select: inventario preparado (0xE7 con {1} objeto(s) de box)", Slot, CountVisibleBoxItems());
		return true;
	}

	internal void ClearCharSelectInventoryPrime()
	{
		if (_charSelectInventoryPrimed)
		{
			_charSelectInventoryPrimed = false;
			_charSelectPrimePanelClosed = false;
			_activeZonePaintPending = false;
			Log.Info("login", "[{0}] priming de inventario del char-select cerrado", Slot);
		}
	}

	private int CountVisibleBoxItems()
	{
		int num = 0;
		int num2 = Math.Min(BoxItems.Count, 120);
		for (int i = 0; i < num2; i++)
		{
			if (BoxItems[i] != 0)
			{
				num++;
			}
		}
		return num;
	}

	public int PaintCharSelectActiveZone925()
	{
		IReadOnlyList<ActiveZone925Frames.Record> loginActiveZone = LoginActiveZone;
		if (loginActiveZone == null || loginActiveZone.Count <= 0)
		{
			return 0;
		}
		if (Environment.GetEnvironmentVariable("RAKION_V925_CHARSEL_EXPERIMENTAL_DRESS") != "1")
		{
			return 0;
		}
		List<byte[]> list = CharSelectDress925.Build(LoginActiveZone);
		foreach (byte[] item in list)
		{
			SendEncryptedFrame(item);
		}
		return list.Count;
	}

	internal void HandleInventoryLeave()
	{
		if (CharSelectPreviewPrimeActive && !_inventoryUiState.IsOpen)
		{
			_activeZonePaintPending = false;
			_charSelectPrimePanelClosed = true;
			SendEncryptedFrame(LobbyFrames.InventoryLeaveResult(0));
			Log.Info("shop", "[{0}] 0x2d del panel primado en el login: cerrado sin estado de servidor", Slot);
			return;
		}
		byte b = _inventoryUiState.Close(InventoryMutationInProgress);
		_activeZonePaintPending = false;
		if (b == 0 && _equipmentBridge925Enabled && ActiveCharId > 0)
		{
			SendEncryptedFrame(EquipmentBridge925.Build(ActiveCharId, _potionSlot, ActiveWireLevels(), ActiveWireCounts(), 3, ActiveAppearances(), ActiveDetails()));
			Log.Info("shop", "[{0}] equipo actual guardado para char-select: personaje={1}", Slot, ActiveCharId);
		}
		SendEncryptedFrame(LobbyFrames.InventoryLeaveResult(b));
		Log.Info("shop", "[{0}] 0x2d InventoryLeave status={1}", Slot, b);
		if (b == 0)
		{
			ClaimCreatureComboGiftAsync();
		}
	}

	private (int Limit, int Start) BoxExpiry(int cell)
	{
		if (cell < 0 || cell >= BoxRowId.Count)
		{
			return (Limit: 0, Start: 0);
		}
		return RowExpiry(BoxRowId[cell]);
	}

	private (int Limit, int Start) RowExpiry(int rowId)
	{
		if (rowId <= 0 || !_boxLimitByRow.TryGetValue(rowId, out (int, int) value))
		{
			return (Limit: 0, Start: 0);
		}
		return value;
	}

	private EquipmentBridge925.RowDetail[] ActiveDetails()
	{
		EquipmentBridge925.RowDetail[] array = new EquipmentBridge925.RowDetail[23];
		for (int i = 0; i < array.Length && i < _potionRowId.Length; i++)
		{
			if (_potionSlot[i] != 0)
			{
				int num = _potionRowId[i];
				var (num2, num3) = RowExpiry(num);
				array[i] = checked(new EquipmentBridge925.RowDetail((uint)num2, (uint)num3, num > 0 && _boxPostedRows.Contains(num), RowSockets(num), RowGrade(num), RowSerial(num), RowDye(num)));
			}
		}
		return array;
	}

	internal void SetBoxPosted(int rowId, bool posted)
	{
		if (posted)
		{
			_boxPostedRows.Add(rowId);
		}
		else
		{
			_boxPostedRows.Remove(rowId);
		}
	}

	private bool BoxPosted(int cell)
	{
		if (cell >= 0 && cell < BoxRowId.Count)
		{
			return _boxPostedRows.Contains(BoxRowId[cell]);
		}
		return false;
	}

	internal void SetBoxLimitTime(int rowId, int limitTime, int periodStart)
	{
		if (limitTime > 0)
		{
			_boxLimitByRow[rowId] = (limitTime, periodStart);
		}
		else
		{
			_boxLimitByRow.Remove(rowId);
		}
	}

	private void ForgetRowsExceptActive()
	{
		HashSet<int> active = new HashSet<int>(_potionRowId);
		foreach (int item in new List<int>(_boxLimitByRow.Keys))
		{
			if (!active.Contains(item))
			{
				_boxLimitByRow.Remove(item);
			}
		}
		_boxPostedRows.RemoveWhere((int rowId) => !active.Contains(rowId));
		foreach (int item2 in new List<int>(_boxExpByRow.Keys))
		{
			if (!active.Contains(item2))
			{
				_boxExpByRow.Remove(item2);
			}
		}
	}

	private void SendStorageSnapshot925()
	{
		List<Shop925Writer.StorageRecord> list = new List<Shop925Writer.StorageRecord>();
		int num = Math.Min(BoxItems.Count, 120);
		for (int i = 0; i < num; i++)
		{
			if (BoxItems[i] != 0)
			{
				list.Add(BoxStorageRecord(i));
			}
		}
		SendEncryptedFrame(Shop925Writer.StorageSnapshot(list));
	}

	private Shop925Writer.StorageRecord BoxStorageRecord(int cell)
	{
		var (num, num2) = BoxExpiry(cell);
		checked
		{
			return new Shop925Writer.StorageRecord((ushort)BoxItems[cell], (byte)cell, BoxRecordLevel(cell), IsPotion(BoxItems[cell]) ? ((uint)Math.Max(1, BoxCount[cell])) : unchecked((uint)CreatureWireExp(BoxItems[cell], BoxRowId[cell])), (uint)num, (uint)num2, BoxPosted(cell), RowAppearance(BoxRowId[cell]), RowSockets(BoxRowId[cell]), RowGrade(BoxRowId[cell]), RowSerial(BoxRowId[cell]), RowDye(BoxRowId[cell]));
		}
	}

	private static uint RowSerial(int rowId)
	{
		if (rowId <= 0)
		{
			return 0u;
		}
		return (uint)rowId;
	}

	private byte BoxRecordLevel(int cell)
	{
		return RecordLevel925.Wire(BoxItems[cell], (cell < BoxLevel.Count) ? BoxLevel[cell] : 0);
	}

	private byte ActiveRecordLevel(byte cell)
	{
		return RecordLevel925.Wire(_potionSlot[cell], ActiveWireLevel(cell, _potionSlot[cell], (cell < _potionLevel.Length) ? _potionLevel[cell] : 0));
	}

	private static ActiveZone925Frames.Record ZoneRecord(Shop925Writer.StorageRecord s)
	{
		return new ActiveZone925Frames.Record(s.ItemId, s.Slot, s.Level, s.Count, s.Expiry, s.PeriodStart, s.Posted, s.Appearance, s.Sockets, s.Grade, s.Serial, s.DyeColor);
	}

	private ActiveZone925Frames.Record ActiveZoneRecord(byte cell)
	{
		int num = ((cell < _potionRowId.Length) ? _potionRowId[cell] : 0);
		var (num2, num3) = RowExpiry(num);
		checked
		{
			return new ActiveZone925Frames.Record((ushort)_potionSlot[cell], cell, ActiveRecordLevel(cell), IsPotion(_potionSlot[cell]) ? ((uint)Math.Max(1, _potionCount[cell])) : unchecked((uint)CreatureWireExp(_potionSlot[cell], num)), (uint)num2, (uint)num3, num > 0 && _boxPostedRows.Contains(num), RowAppearance(num), RowSockets(num), RowGrade(num), RowSerial(num), RowDye(num));
		}
	}

	public void RepaintActiveZone925()
	{
		if (_inventoryUiState.IsOpen || !CharSelectPreviewPrimeActive)
		{
		}
		if (Environment.GetEnvironmentVariable("RAKION_V925_INVENTORY_ACTIVE_SYNC") != "1")
		{
			return;
		}
		List<ActiveZone925Frames.Record> list = new List<ActiveZone925Frames.Record>(120);
		int num = Math.Min(BoxItems.Count, 120);
		for (int i = 0; i < num; i++)
		{
			if (BoxItems[i] != 0)
			{
				list.Add(ZoneRecord(BoxStorageRecord(i)));
			}
		}
		List<ActiveZone925Frames.Record> list2 = new List<ActiveZone925Frames.Record>(23);
		byte b = 0;
		while (b < 23 && b < _potionSlot.Length)
		{
			if (_potionSlot[b] != 0)
			{
				list2.Add(ActiveZoneRecord(b));
			}
			b++;
		}
		List<byte> list3 = new List<byte>(list2.Count);
		foreach (ActiveZone925Frames.Record item in list2)
		{
			list3.Add(item.Slot);
		}
		List<byte> allowedCells = ActiveZone925Frames.ParseCells(Environment.GetEnvironmentVariable("RAKION_V925_ACTIVE_PAINT_CELLS"));
		list3.RemoveAll((byte cell) => !allowedCells.Contains(cell));
		if (list3.Count == 0)
		{
			return;
		}
		List<byte[]> list4 = ActiveZone925Frames.Build(list, list2, list3, mirrorMoveOrder: false, restoreBoxSnapshot: false);
		foreach (byte[] item2 in list4)
		{
			SendEncryptedFrame(item2);
		}
		Log.Ok("shop", "[{0}] zona activa v925 repintada: {1} objeto(s) en {2} frame(s)", Slot, list2.Count, list4.Count);
	}

	public void SetBoxItems(IReadOnlyList<StorageItem> boxGear)
	{
		BoxItems = new List<int>(new int[120]);
		BoxCount = new List<int>(new int[120]);
		BoxLevel = new List<int>(new int[120]);
		BoxRowId = new List<int>(new int[120]);
		ForgetRowsExceptActive();
		foreach (StorageItem item in boxGear)
		{
			if (item.LimitTime > 0)
			{
				_boxLimitByRow[item.Id] = (item.LimitTime, item.PeriodStart);
			}
			if (item.Posted)
			{
				_boxPostedRows.Add(item.Id);
			}
			SetRowAppearance(item.Id, item.Appearance);
			SetRowDye(item.Id, item.DyeColor);
			SetBoxRowExp(item.Id, item.Exp);
			bool flag = item.Cell >= 0 && item.Cell < BoxItems.Count && (BoxItems[item.Cell] == 0 || (IsPotion(item.ItemId) && BoxItems[item.Cell] == item.ItemId));
			int num = ((IsPotion(item.ItemId) && !flag) ? BoxItems.IndexOf(item.ItemId) : (-1));
			if (num < 0 && flag)
			{
				num = item.Cell;
			}
			if (num < 0)
			{
				num = BoxItems.IndexOf(0);
			}
			if (num >= 0)
			{
				if (BoxItems[num] == item.ItemId && IsPotion(item.ItemId))
				{
					BoxCount[num]++;
					continue;
				}
				BoxItems[num] = item.ItemId;
				BoxCount[num] = 1;
				BoxLevel[num] = item.Level;
				BoxRowId[num] = item.Id;
			}
		}
	}

	public Task<bool> PersistStorageLayoutAsync(int? characterId = null)
	{
		return _server.Db.SaveInventoryLayoutAsync(GameInfoId, characterId ?? ActiveCharId, _potionSlot, _potionRowId, BoxItems, BoxRowId, null, _potionCount, BoxCount);
	}

	public byte AddBoxItemStacked(int itemId, int level = 0, int rowId = 0)
	{
		if (IsPotion(itemId))
		{
			int num = BoxItems.IndexOf(itemId);
			if (num >= 0)
			{
				BoxCount[num]++;
				return (byte)num;
			}
		}
		int num2 = BoxItems.IndexOf(0);
		if (num2 < 0)
		{
			return 0;
		}
		BoxItems[num2] = itemId;
		BoxCount[num2] = 1;
		BoxLevel[num2] = level;
		BoxRowId[num2] = rowId;
		return (byte)num2;
	}

	public void SetBoxCell(ushort slot, int itemId, int level, int rowId)
	{
		if (slot >= BoxItems.Count || BoxItems[slot] != 0)
		{
			throw new InvalidOperationException("Celula del box no disponible.");
		}
		BoxItems[slot] = itemId;
		BoxCount[slot] = 1;
		BoxLevel[slot] = level;
		BoxRowId[slot] = rowId;
	}

	public void ApplyStorageGrant(int itemId, int slot, int level, int rowId)
	{
		if (slot < 0 || slot >= BoxItems.Count)
		{
			throw new ArgumentOutOfRangeException("slot");
		}
		if (BoxItems[slot] == itemId && IsPotion(itemId))
		{
			BoxCount[slot]++;
		}
		else
		{
			SetBoxCell((ushort)slot, itemId, level, rowId);
		}
	}

	public (int ItemId, int RowId) ClearBoxCell(byte slot)
	{
		if (slot >= BoxItems.Count)
		{
			return (ItemId: 0, RowId: 0);
		}
		int num = BoxItems[slot];
		if (num == 0)
		{
			return (ItemId: 0, RowId: 0);
		}
		int item = BoxRowId[slot];
		BoxItems[slot] = 0;
		BoxCount[slot] = 0;
		BoxLevel[slot] = 0;
		BoxRowId[slot] = 0;
		return (ItemId: num, RowId: item);
	}

	private async Task HandleInventoryMoveAsync(byte[] data)
	{
		if (!InventoryMoveRequest.TryParse(data, out var request))
		{
			Disconnect(62);
			return;
		}
		byte srcType = request.SourceType;
		byte srcSlot = request.SourceSlot;
		byte destType = request.DestinationType;
		byte destSlot = request.DestinationSlot;
		if (!Shop925Writer.TryLegacySlot(srcType, srcSlot, out var slot) || !Shop925Writer.TryLegacySlot(destType, destSlot, out var slot2))
		{
			if (srcType <= 1 && destType <= 1 && srcSlot < ((srcType == 0) ? 150 : 23) && destSlot < ((destType == 0) ? 150 : 23))
			{
				SendEncryptedFrame(Shop925Writer.MoveResult(4, srcType, srcSlot, 0, destType, destSlot, 0));
			}
			else
			{
				Disconnect(62);
			}
			return;
		}
		srcSlot = slot;
		destSlot = slot2;
		byte b = _inventoryUiState.MutationStatus(ShopBuyInProgress);
		if (b != 0)
		{
			SendPotionSlotMove(srcType, srcSlot, 0, destType, destSlot, 0, 0, 0, b);
			return;
		}
		if (!TryStartInventoryMutation())
		{
			SendPotionSlotMove(srcType, srcSlot, 0, destType, destSlot, 0, 0, 0, 2);
			return;
		}
		try
		{
			if (!InventoryMoveRules.IsCoordinateValid(srcType, srcSlot) || !InventoryMoveRules.IsCoordinateValid(destType, destSlot))
			{
				Disconnect(62);
				return;
			}
			int srcItem = ReadCell(srcType, srcSlot);
			int destItem = ReadCell(destType, destSlot);
			int srcCnt = ReadCount(srcType, srcSlot);
			int destCnt = ReadCount(destType, destSlot);
			int srcLvl = ReadLevel(srcType, srcSlot);
			int destLvl = ReadLevel(destType, destSlot);
			int srcRow = ReadRowId(srcType, srcSlot);
			int destRow = ReadRowId(destType, destSlot);
			if (srcItem == 0)
			{
				SendPotionSlotMove(srcType, srcSlot, 0, destType, destSlot, 0, 0, 0, 3);
				return;
			}
			if (srcType == destType && srcSlot == destSlot)
			{
				SendPotionSlotMove(srcType, srcSlot, srcItem, destType, destSlot, destItem, srcLvl, destLvl, 0);
				return;
			}
			if (!CanPlaceInActiveZone(destItem, srcType, srcSlot) || !CanPlaceInActiveZone(srcItem, destType, destSlot))
			{
				SendPotionSlotMove(srcType, srcSlot, 0, destType, destSlot, 0, 0, 0, 4);
				Log.Warn("shop", "[{0}] 0x31 objeto incompatible con slot activo", Slot);
				return;
			}
			await _storageMutationLock.WaitAsync();
			try
			{
				WriteCell(srcType, srcSlot, destItem);
				WriteCount(srcType, srcSlot, destCnt);
				WriteLevel(srcType, srcSlot, destLvl);
				WriteRowId(srcType, srcSlot, destRow);
				WriteCell(destType, destSlot, srcItem);
				WriteCount(destType, destSlot, srcCnt);
				WriteLevel(destType, destSlot, srcLvl);
				WriteRowId(destType, destSlot, srcRow);
				bool flag = GameInfoId > 0 && ActiveCharId > 0;
				if (flag)
				{
					flag = await _server.Db.SaveInventoryLayoutAsync(GameInfoId, ActiveCharId, _potionSlot, _potionRowId, BoxItems, BoxRowId, null, _potionCount, BoxCount);
				}
				if (!flag)
				{
					WriteCell(srcType, srcSlot, srcItem);
					WriteCount(srcType, srcSlot, srcCnt);
					WriteLevel(srcType, srcSlot, srcLvl);
					WriteRowId(srcType, srcSlot, srcRow);
					WriteCell(destType, destSlot, destItem);
					WriteCount(destType, destSlot, destCnt);
					WriteLevel(destType, destSlot, destLvl);
					WriteRowId(destType, destSlot, destRow);
					SendPotionSlotMove(srcType, srcSlot, srcItem, destType, destSlot, destItem, srcLvl, destLvl, 2);
					Log.Warn("shop", "[{0}] 0x31 move no persistiu; estado restaurado", Slot);
					return;
				}
				if (srcType != 0 || destType != 0)
				{
					RefreshActiveItems(await _server.Db.LoadItemsAsync(ActiveCharId));
				}
				int newSrcItem = ReadCell(srcType, srcSlot);
				int newDestItem = ReadCell(destType, destSlot);
				SendPotionSlotMove(srcType, srcSlot, newSrcItem, destType, destSlot, newDestItem, ReadWireLevel(srcType, srcSlot), ReadWireLevel(destType, destSlot), 0);
				Log.Ok("shop", "[{0}] 0x31 move: ({1}:{2} item={5} +{7}) <-> ({3}:{4} item={6} +{8})", Slot, srcType, srcSlot, destType, destSlot, srcItem, destItem, srcLvl, destLvl);
				if (srcType != 0 || destType != 0)
				{
					SendCreatureCombo();
				}
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	private bool CanPlaceInActiveZone(int itemId, byte type, byte slot)
	{
		if (type == 0 || itemId == 0)
		{
			return true;
		}
		ItemDef itemDef = _server.FindItemDef(itemId);
		if (itemDef != null)
		{
			return EquipmentRules.CanPlace(itemDef, slot, EquipProfile());
		}
		return false;
	}

	private int ReadCell(byte type, byte slot)
	{
		if (type != 0)
		{
			if (slot >= _potionSlot.Length)
			{
				return 0;
			}
			return _potionSlot[slot];
		}
		if (slot >= BoxItems.Count)
		{
			return 0;
		}
		return BoxItems[slot];
	}

	private void WriteCell(byte type, byte slot, int item)
	{
		if (type == 0)
		{
			if (slot < BoxItems.Count)
			{
				BoxItems[slot] = item;
			}
		}
		else if (slot < _potionSlot.Length)
		{
			_potionSlot[slot] = item;
		}
	}

	private int ReadCount(byte type, byte slot)
	{
		if (type != 0)
		{
			if (slot >= _potionCount.Length)
			{
				return 0;
			}
			return _potionCount[slot];
		}
		if (slot >= BoxCount.Count)
		{
			return 0;
		}
		return BoxCount[slot];
	}

	private void WriteCount(byte type, byte slot, int count)
	{
		if (type == 0)
		{
			if (slot < BoxCount.Count)
			{
				BoxCount[slot] = count;
			}
		}
		else if (slot < _potionCount.Length)
		{
			_potionCount[slot] = count;
		}
	}

	private int ReadLevel(byte type, byte slot)
	{
		if (type != 0)
		{
			if (slot >= _potionLevel.Length)
			{
				return 0;
			}
			return _potionLevel[slot];
		}
		if (slot >= BoxLevel.Count)
		{
			return 0;
		}
		return BoxLevel[slot];
	}

	private int ReadWireLevel(byte type, byte slot)
	{
		if (type != 0 && slot < _potionLevel.Length)
		{
			return ActiveWireLevel(slot, _potionSlot[slot], _potionLevel[slot]);
		}
		return ReadLevel(type, slot);
	}

	private void WriteLevel(byte type, byte slot, int level)
	{
		if (type == 0)
		{
			if (slot < BoxLevel.Count)
			{
				BoxLevel[slot] = level;
			}
		}
		else if (slot < _potionLevel.Length)
		{
			_potionLevel[slot] = level;
		}
	}

	private int ReadRowId(byte type, byte slot)
	{
		if (type != 0)
		{
			if (slot >= _potionRowId.Length)
			{
				return 0;
			}
			return _potionRowId[slot];
		}
		if (slot >= BoxRowId.Count)
		{
			return 0;
		}
		return BoxRowId[slot];
	}

	private void WriteRowId(byte type, byte slot, int rowId)
	{
		if (type == 0)
		{
			if (slot < BoxRowId.Count)
			{
				BoxRowId[slot] = rowId;
			}
		}
		else if (slot < _potionRowId.Length)
		{
			_potionRowId[slot] = rowId;
		}
	}

	private static bool IsPotion(int itemId)
	{
		return StorageEconomyRules.IsPotion(itemId);
	}

	public void LoadPotionSlot(IReadOnlyList<(int Cell, int ItemId, int Count)> entries)
	{
		for (int i = 17; i < _potionSlot.Length; i++)
		{
			_potionSlot[i] = 0;
			_potionCount[i] = 0;
			_potionLevel[i] = 0;
			_potionRowId[i] = 0;
			_fieldPotionPending[i] = 0;
		}
		foreach (var (num, num2, num3) in entries)
		{
			if (num >= 0 && num < _potionSlot.Length && (num < 17 || InventoryEntitlementRules.IsPotionCellUnlocked(num, PotionSlotCount)))
			{
				_potionSlot[num] = num2;
				_potionCount[num] = num3;
			}
		}
	}

	public void LoadActiveItems(IReadOnlyList<UserItem> items)
	{
		for (int i = 0; i < 17; i++)
		{
			_potionSlot[i] = 0;
			_potionCount[i] = 0;
			_potionLevel[i] = 0;
			_potionRowId[i] = 0;
		}
		foreach (UserItem item in items)
		{
			if (item.Slot < 17 && _server.FindItemDef(item.ItemId) != null)
			{
				_potionSlot[item.Slot] = item.ItemId;
				_potionCount[item.Slot] = 1;
				_potionLevel[item.Slot] = item.Level;
				_potionRowId[item.Slot] = item.Id;
				SetRowAppearance(item.Id, item.Appearance);
				SetRowDye(item.Id, item.DyeColor);
				SetBoxLimitTime(item.Id, item.LimitTime, item.PeriodStart);
				SetBoxPosted(item.Id, item.Posted);
			}
		}
	}

	public void ResetFieldPotionUsage()
	{
		lock (_fieldPotionSync)
		{
			Array.Clear(_fieldPotionUsed, 0, _fieldPotionUsed.Length);
		}
	}

	public bool AuthorizeFieldPotionUse(byte cell, short requestedItemId, byte fieldMode)
	{
		lock (_fieldPotionSync)
		{
			int equippedItemId = ((cell < _potionSlot.Length) ? _potionSlot[cell] : 0);
			int num = ((cell < _potionCount.Length) ? _potionCount[cell] : 0);
			bool used = cell < _fieldPotionUsed.Length && _fieldPotionUsed[cell];
			if (!FieldPotionRules.CanUse(new FieldPotionUseContext(cell, requestedItemId, fieldMode, PotionSlotCount, equippedItemId, num, used)))
			{
				return false;
			}
			FieldPotionReservationState next = new FieldPotionReservationState(num, _fieldPotionPending[cell]);
			if (!FieldPotionRules.TryReserve(next, out next))
			{
				return false;
			}
			_potionCount[cell] = next.AvailableCount;
			_fieldPotionPending[cell] = next.PendingCount;
			_fieldPotionUsed[cell] = true;
			return true;
		}
	}

	public async Task PersistFieldPotionUseAsync(byte cell, int itemId)
	{
		await _storageMutationLock.WaitAsync();
		try
		{
			FieldPotionConsumeRequest request = new FieldPotionConsumeRequest(GameInfoId, ActiveCharId, cell, itemId);
			FieldPotionConsumeResult fieldPotionConsumeResult = await _server.Db.ConsumeFieldPotionAsync(request);
			if (!fieldPotionConsumeResult.Success)
			{
				lock (_fieldPotionSync)
				{
					FieldPotionReservationState fieldPotionReservationState = FieldPotionRules.Fail(new FieldPotionReservationState(_potionCount[cell], _fieldPotionPending[cell]));
					_fieldPotionPending[cell] = fieldPotionReservationState.PendingCount;
				}
				Log.Error("potion", "[{0}] consumo no guardado: char={1} slot={2} objeto={3}", Slot, ActiveCharId, cell, itemId);
				Disconnect(210);
				return;
			}
			lock (_fieldPotionSync)
			{
				FieldPotionReservationState fieldPotionReservationState2 = FieldPotionRules.Commit(new FieldPotionReservationState(_potionCount[cell], _fieldPotionPending[cell]), fieldPotionConsumeResult.RemainingCount);
				_potionCount[cell] = fieldPotionReservationState2.AvailableCount;
				_fieldPotionPending[cell] = fieldPotionReservationState2.PendingCount;
			}
		}
		finally
		{
			_storageMutationLock.Release();
		}
	}

	private void SendPotionSlotMove(byte srcType, byte srcSlot, int newSrcItem, byte destType, byte destSlot, int newDestItem, int newSrcLvl = 0, int newDestLvl = 0, byte status = 0)
	{
		SendEncryptedFrame(Shop925Writer.MoveResult(status, srcType, Shop925Writer.WireSlot(srcType, srcSlot), InventoryMoveMetadata(newDestItem, newDestLvl), destType, Shop925Writer.WireSlot(destType, destSlot), InventoryMoveMetadata(newSrcItem, newSrcLvl)));
	}

	private static byte InventoryMoveMetadata(int itemId, int level)
	{
		if (itemId != 0 && !IsPotion(itemId))
		{
			return (byte)((level <= 0) ? 1u : ((uint)level));
		}
		return 0;
	}

	private void SendLevelUp()
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(81).WriteBytes(ProgressionResponseBodies.LevelUp(CharLevel, checked((ushort)CharLevelPoint)));
		SendEncryptedFrame(packetWriter.ToArray());
		Log.Ok("level", "[{0}] 0x51 level-up -> nivel {1} (levelPoint {2}) al cliente", Slot, CharLevel, CharLevelPoint);
	}

	internal void BeginInventoryArrange(byte[] data)
	{
		HandleInventoryArrangeAsync(data);
	}

	private async Task HandleInventoryArrangeAsync(byte[] data)
	{
		if (data.Length < 1)
		{
			Log.Warn("inventory", "[{0}] 0xB2 payload vacío", Slot);
			return;
		}
		byte bag = data[0];
		bool arranged = false;
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) == 0 && TryStartInventoryMutation())
		{
			try
			{
				arranged = await ArrangeBagAsync(bag);
			}
			catch (Exception ex)
			{
				Log.Warn("inventory", "[{0}] 0xB2 error: {1}", Slot, ex.Message);
			}
			finally
			{
				FinishInventoryMutation();
			}
		}
		if (!arranged)
		{
			Log.Warn("inventory", "[{0}] 0xB2 bolsa {1} sin ordenar", Slot, bag);
		}
		Shop925Writer.StorageRecord?[] cells;
		try
		{
			cells = BagRecords(bag);
		}
		catch (Exception ex2)
		{
			Log.Warn("inventory", "[{0}] 0xB2 bolsa {1} ilegible: {2}", Slot, bag, ex2.Message);
			cells = new Shop925Writer.StorageRecord?[30];
		}
		SendEncryptedFrame(InventoryArrangeFrames.Result(bag, cells));
	}

	private async Task<bool> ArrangeBagAsync(byte bag)
	{
		await _storageMutationLock.WaitAsync();
		try
		{
			if (!InventoryArrangeRules.IsBagUsable(bag, BagCount, 120))
			{
				return false;
			}
			int[] array = InventoryArrangeRules.Order(BoxItems, BoxLevel, bag);
			if (InventoryArrangeRules.IsIdentity(array, bag))
			{
				return true;
			}
			int first = bag * 30;
			int size = array.Length;
			int[] items = new int[size];
			int[] counts = new int[size];
			int[] levels = new int[size];
			int[] rows = new int[size];
			for (int i = 0; i < size; i++)
			{
				byte slot = (byte)(first + i);
				items[i] = ReadCell(0, slot);
				counts[i] = ReadCount(0, slot);
				levels[i] = ReadLevel(0, slot);
				rows[i] = ReadRowId(0, slot);
			}
			for (int j = 0; j < size; j++)
			{
				byte slot2 = (byte)(first + j);
				int num = array[j] - first;
				bool flag = array[j] < 0;
				WriteCell(0, slot2, (!flag) ? items[num] : 0);
				WriteCount(0, slot2, (!flag) ? counts[num] : 0);
				WriteLevel(0, slot2, (!flag) ? levels[num] : 0);
				WriteRowId(0, slot2, (!flag) ? rows[num] : 0);
			}
			bool flag2 = GameInfoId > 0 && ActiveCharId > 0;
			if (flag2)
			{
				flag2 = await _server.Db.SaveInventoryLayoutAsync(GameInfoId, ActiveCharId, _potionSlot, _potionRowId, BoxItems, BoxRowId, null, _potionCount, BoxCount);
			}
			if (flag2)
			{
				Log.Ok("inventory", "[{0}] 0xB2 bolsa {1} ordenada", Slot, bag);
				return true;
			}
			for (int k = 0; k < size; k++)
			{
				byte slot3 = (byte)(first + k);
				WriteCell(0, slot3, items[k]);
				WriteCount(0, slot3, counts[k]);
				WriteLevel(0, slot3, levels[k]);
				WriteRowId(0, slot3, rows[k]);
			}
			return false;
		}
		finally
		{
			_storageMutationLock.Release();
		}
	}

	private Shop925Writer.StorageRecord?[] BagRecords(byte bag)
	{
		Shop925Writer.StorageRecord?[] array = new Shop925Writer.StorageRecord?[30];
		int num = bag * 30;
		int num2 = Math.Min(BoxItems.Count, 120);
		for (int i = 0; i < array.Length; i++)
		{
			int num3 = num + i;
			if (num3 < num2 && BoxItems[num3] != 0)
			{
				array[i] = BoxStorageRecord(num3);
			}
		}
		return array;
	}

	public async Task ApplyOnlineInventoryRefreshAsync(IReadOnlyList<UserItem> activeItems, IReadOnlyList<StorageItem> storageItems, IReadOnlyList<(int Cell, int ItemId, int Count)> quickslot)
	{
		await _storageMutationLock.WaitAsync();
		try
		{
			int[] oldItems = BoxItems.ToArray();
			int[] oldCounts = BoxCount.ToArray();
			Items = new List<UserItem>(activeItems);
			SetBoxItems(storageItems);
			LoadActiveItems(activeItems);
			LoadPotionSlot(quickslot);
			PublishBoxExpirationDelta(oldItems, oldCounts);
		}
		finally
		{
			_storageMutationLock.Release();
		}
	}

	private void PublishBoxExpirationDelta(int[] oldItems, int[] oldCounts)
	{
		int num = Math.Min(oldItems.Length, BoxItems.Count);
		for (int i = 0; i < num; i++)
		{
			if (oldItems[i] != BoxItems[i] || oldCounts[i] != BoxCount[i])
			{
				SendStorageSnapshot925();
				break;
			}
		}
	}

	internal void BeginInventoryMove(byte[] data)
	{
		HandleInventoryMoveAsync(data);
	}

	internal void BeginInventoryBuy(byte[] data)
	{
		HandleStoragePurchaseAsync(data);
	}

	internal void BeginInventorySell(byte[] data)
	{
		HandleStorageSaleAsync(data);
	}

	internal void BeginInventorySplitPotion(byte[] data)
	{
		HandleInventorySplitPotionAsync(data);
	}

	private async Task HandleInventorySplitPotionAsync(byte[] data)
	{
		if (!InventorySplitPotionRequest.TryParse(data, out var request))
		{
			Log.Warn("inventory", "[{0}] 0x12E payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(InventorySplitPotionFrames.Result(1, 0));
			return;
		}
		byte cell = request.Cell;
		byte b = cell;
		byte b2 = (byte)((_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation()) ? 1 : 0);
		if (b2 == 0)
		{
			try
			{
				(b2, b) = await SplitBoxPotionAsync(cell, request.Quantity);
			}
			finally
			{
				FinishInventoryMutation();
			}
		}
		if (b2 == 0)
		{
			SendStorageSnapshot925();
			Log.Ok("inventory", "[{0}] 0x12E casilla {1}: {2} pociones a la casilla {3}", Slot, cell, request.Quantity, b);
		}
		else
		{
			Log.Warn("inventory", "[{0}] 0x12E casilla {1} cantidad {2} rechazado: {3}", Slot, cell, request.Quantity, b2);
		}
		SendEncryptedFrame(InventorySplitPotionFrames.Result(b2, b));
	}

	private async Task<(byte Status, byte Target)> SplitBoxPotionAsync(byte cell, uint quantity)
	{
		await _storageMutationLock.WaitAsync();
		try
		{
			int usableCells = Math.Min(120, BagCount * 30);
			int num = ReadCell(0, cell);
			int count = ReadCount(0, cell);
			int num2 = InventorySplitPotionRules.FreeCell(BoxItems, usableCells);
			byte b = InventorySplitPotionRules.Validate(cell, usableCells, num, count, quantity, num2);
			if (b != 0)
			{
				return (Status: b, Target: cell);
			}
			byte target = (byte)num2;
			WriteCell(0, target, num);
			WriteCount(0, target, (int)quantity);
			WriteLevel(0, target, ReadLevel(0, cell));
			WriteRowId(0, target, 0);
			WriteCount(0, cell, count - (int)quantity);
			bool flag = GameInfoId > 0 && ActiveCharId > 0;
			if (flag)
			{
				flag = await _server.Db.SaveInventoryLayoutAsync(GameInfoId, ActiveCharId, _potionSlot, _potionRowId, BoxItems, BoxRowId, null, _potionCount, BoxCount);
			}
			if (flag)
			{
				return (Status: 0, Target: target);
			}
			WriteCount(0, cell, count);
			WriteCell(0, target, 0);
			WriteCount(0, target, 0);
			WriteLevel(0, target, 0);
			WriteRowId(0, target, 0);
			return (Status: 1, Target: cell);
		}
		finally
		{
			_storageMutationLock.Release();
		}
	}

	internal void BeginInventoryStackPotion(byte[] data)
	{
		HandleInventoryStackPotionAsync(data);
	}

	private async Task HandleInventoryStackPotionAsync(byte[] data)
	{
		if (!InventoryStackPotionRequest.TryParse(data, out var request))
		{
			Disconnect(224);
			return;
		}
		if (request.Source >= 120)
		{
			Disconnect(224);
			return;
		}
		if (request.Destination >= 120)
		{
			Disconnect(225);
			return;
		}
		byte source = request.Source;
		byte destination = request.Destination;
		byte b = _inventoryUiState.MutationStatus(ShopBuyInProgress);
		bool flag = b == 0 && TryStartInventoryMutation();
		if (b == 0 && !flag)
		{
			b = 2;
		}
		int itemId = 0;
		int num = 0;
		if (flag)
		{
			try
			{
				itemId = ReadCell(0, source);
				int num2 = ReadCell(0, destination);
				b = InventoryStackPotionRules.Validate(source, destination, itemId, num2, _server.FindItemDef(itemId), _server.FindItemDef(num2));
				if (b == 0)
				{
					(b, num) = await StackBoxPotionAsync(source, destination);
				}
			}
			finally
			{
				FinishInventoryMutation();
			}
		}
		SendEncryptedFrame(InventoryStackPotionFrames.Result(b));
		if (b != 0)
		{
			Log.Warn("inventory", "[{0}] stack {1}->{2} rechazado: {3}", Slot, source, destination, b);
		}
		else
		{
			Log.Ok("inventory", "[{0}] stack {1}->{2} objeto {3}: {4} en la casilla {2}", Slot, source, destination, itemId, num);
		}
	}

	private async Task<(byte Status, int Total)> StackBoxPotionAsync(byte source, byte destination)
	{
		await _storageMutationLock.WaitAsync();
		try
		{
			int item = ReadCell(0, source);
			int count = ReadCount(0, source);
			int level = ReadLevel(0, source);
			int row = ReadRowId(0, source);
			int destinationCount = ReadCount(0, destination);
			int num = ReadCell(0, destination);
			PotionRetag? retag = ((item != num) ? new PotionRetag?(new PotionRetag(source, item, num)) : null);
			WriteCount(0, destination, destinationCount + count);
			WriteCell(0, source, 0);
			WriteCount(0, source, 0);
			WriteLevel(0, source, 0);
			WriteRowId(0, source, 0);
			bool flag = GameInfoId > 0 && ActiveCharId > 0;
			if (flag)
			{
				flag = await _server.Db.SaveInventoryLayoutAsync(GameInfoId, ActiveCharId, _potionSlot, _potionRowId, BoxItems, BoxRowId, retag, _potionCount, BoxCount);
			}
			if (flag)
			{
				return (Status: 0, Total: destinationCount + count);
			}
			WriteCount(0, destination, destinationCount);
			WriteCell(0, source, item);
			WriteCount(0, source, count);
			WriteLevel(0, source, level);
			WriteRowId(0, source, row);
			return (Status: 3, Total: 0);
		}
		finally
		{
			_storageMutationLock.Release();
		}
	}

	internal void BeginItemChange925(byte[] data)
	{
		HandleItemChange925Async(data);
	}

	private async Task HandleItemChange925Async(byte[] data)
	{
		if (!ItemChangeRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0xBE payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(ItemChangeFrames.Result(1, 0, 0));
			return;
		}
		ushort oldItemId = (ushort)((request.TargetSlot < BoxItems.Count) ? ((ushort)BoxItems[request.TargetSlot]) : 0);
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation())
		{
			SendEncryptedFrame(ItemChangeFrames.Result(1, oldItemId, 0));
			return;
		}
		try
		{
			await _storageMutationLock.WaitAsync();
			try
			{
				int? num = await _server.UseItemChangeAsync(this, request);
				if (!num.HasValue)
				{
					Log.Warn("shop", "[{0}] 0xBE Item Change casilla {1} -> clase {2} rechazado (objeto {3})", Slot, request.TargetSlot, request.NewClass, oldItemId);
					SendEncryptedFrame(ItemChangeFrames.Result(1, oldItemId, 0));
				}
				else
				{
					SendStorageSnapshot925();
					SendEncryptedFrame(Shop925Writer.StorageCellCleared(request.ConsumableSlot));
					SendEncryptedFrame(ItemChangeFrames.Result(0, oldItemId, checked((ushort)num.Value)));
				}
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	internal void BeginItemUse925(byte[] data)
	{
		HandleItemUse925Async(data);
	}

	private async Task HandleItemUse925Async(byte[] data)
	{
		if (!ItemUseRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0xD6 payload inválido ({1} B)", Slot, data.Length);
			SendItemUseResult(1);
			return;
		}
		if (request.ItemId == 10105)
		{
			await HandleStatExtensionUseAsync(request);
			return;
		}
		if (request.ItemId == 10000)
		{
			await UsePowerUserCardAsync(request.Slot, delegate
			{
				SendItemUseResult(1);
			});
			return;
		}
		if (WorldServer.IsWalletItem(request.ItemId))
		{
			await HandleRCashItemUseAsync(request);
			return;
		}
		if (GachaRules.Ticket(request.ItemId).HasValue)
		{
			await HandleGachaTicketUseAsync(request);
			return;
		}
		if (request.ItemId == 10014)
		{
			await HandleStageLevelFreeUseAsync(request);
			return;
		}
		if (RandomMaterialRules.IsBag(request.ItemId))
		{
			await HandleRandomMaterialUseAsync(request);
			return;
		}
		if (WorldServer.IsEffectItem(request.ItemId))
		{
			await HandleEffectItemUseAsync(request);
			return;
		}
		if (BoxContentRules.IsBox(request.ItemId))
		{
			await HandleBoxUseAsync(request);
			return;
		}
		if (_server.IsQuestScroll(request.ItemId))
		{
			await HandleQuestScrollUseAsync(request);
			return;
		}
		ItemDef itemDef = _server.FindItemDef(request.ItemId);
		IReadOnlyList<int> members = _server.ExpandSetMembers(request.ItemId);
		if (itemDef == null || itemDef.Type != 10)
		{
			Log.Warn("shop", "[{0}] 0xD6 casilla {1} objeto {2} no es un set abrible (type={3})", Slot, request.Slot, request.ItemId, ((int?)itemDef?.Type) ?? (-1));
			SendItemUseResult(1);
			return;
		}
		if (members.Count != 6)
		{
			Log.Warn("shop", "[{0}] 0xD6 set {1} sin composición en iteminfo", Slot, request.ItemId);
			SendItemUseResult(4);
			return;
		}
		if (request.Slot >= BoxItems.Count || BoxItems[request.Slot] != request.ItemId)
		{
			Log.Warn("shop", "[{0}] 0xD6 casilla {1} no contiene el set {2} (actual={3})", Slot, request.Slot, request.ItemId, (request.Slot < BoxItems.Count) ? BoxItems[request.Slot] : (-1));
			SendItemUseResult(1);
			return;
		}
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0)
		{
			SendItemUseResult(1);
			return;
		}
		if (!TryStartInventoryMutation())
		{
			SendItemUseResult(1);
			return;
		}
		try
		{
			await _storageMutationLock.WaitAsync();
			try
			{
				int opened = await _server.UnpackStorageSetAsync(this, request.Slot, request.ItemId, members);
				if (opened == 0)
				{
					SendItemUseResult(3);
					return;
				}
				SetBoxItems(await _server.Db.LoadStorageItemsAsync(GameInfoId));
				SendItemUseResult(0);
				SendStorageSnapshot925();
				Log.Ok("shop", "[{0}] 0xD6 set {1} desglosado en {2} piezas", Slot, request.ItemId, opened);
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	private async Task HandleStatExtensionUseAsync(ItemUseRequest request)
	{
		if (request.Slot >= BoxItems.Count || BoxItems[request.Slot] != request.ItemId)
		{
			Log.Warn("shop", "[{0}] 0xD6 casilla {1} no contiene Stat extension (actual={2})", Slot, request.Slot, (request.Slot < BoxItems.Count) ? BoxItems[request.Slot] : (-1));
			SendItemUseResult(1);
			return;
		}
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0)
		{
			SendItemUseResult(1);
			return;
		}
		if (!TryStartInventoryMutation())
		{
			SendItemUseResult(1);
			return;
		}
		try
		{
			await _storageMutationLock.WaitAsync();
			try
			{
				StatExtensionUseResult result = await _server.UseStatExtensionAsync(this, request.Slot);
				if (result.Status != 0)
				{
					Log.Warn("shop", "[{0}] 0xD6 Stat extension rechazado: {1}", Slot, result.Status);
					SendItemUseResult(4);
				}
				else
				{
					SetBoxItems(await _server.Db.LoadStorageItemsAsync(GameInfoId));
					SendEncryptedFrame(Shop925Writer.StorageCellCleared(request.Slot));
					SendEncryptedFrame(Shop925Writer.StatAllocationLimit(CharacterStatRules.AllocationLimit(statExtensionActive: true), result.Expiry));
					SendItemUseResult(6);
				}
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	private void SendItemUseResult(byte status)
	{
		SendEncryptedFrame(Shop925Writer.UseItemResult(status));
		Log.Info("shop", "[{0}] 0xD6 resultado status={1}", Slot, status);
	}

	internal void SetLadder(int characterId, LadderRecord record)
	{
		_ladderRecords[characterId] = record;
	}

	private async Task SendLadderLogin925Async()
	{
		if (!IsLadder)
		{
			return;
		}
		try
		{
			int[] characterIds = LoginCharList?.Chars.Select((CharSummary character) => character.CharacterId).ToArray() ?? Array.Empty<int>();
			IReadOnlyDictionary<int, LadderRecord> readOnlyDictionary = await _server.LoadLadderAsync(characterIds);
			if (!Connected)
			{
				return;
			}
			SendEncryptedFrame(LadderFrames.LevelTable());
			foreach (var (characterId, record) in readOnlyDictionary)
			{
				SetLadder(characterId, record);
				SendEncryptedFrame(LadderFrames.Character(characterId, record));
			}
			Log.Info("ladder", "[{0}] fichas Ladder enviadas: {1} personaje(s)", Slot, readOnlyDictionary.Count);
		}
		catch (Exception ex)
		{
			Log.Warn("ladder", "[{0}] fichas Ladder: {1}", Slot, ex.Message);
		}
	}

	internal void EnterLadderRoom(Field field)
	{
		SendEncryptedFrame(LadderFrames.CancelAck(field.LadderMode, 0));
		ApplyRoomConfiguration(field);
		SendRoomJoinDetail(field, string.Empty, includeModeZeroAck: false, pushed: true);
	}

	private void TryAutoStartLadder(Field field)
	{
		ClientSession master;
		lock (field.SyncRoot)
		{
			if (!field.LadderAllReady())
			{
				return;
			}
			master = field.Master;
		}
		if (master != null && master.TryStartMatch(field, arm: true))
		{
			Log.Ok("ladder", "sala Ladder {0}: partida iniciada", field.Id);
		}
	}

	internal void BeginLetterPickup925(byte[] data)
	{
		HandleLetterPickupAsync(data);
	}

	private async Task HandleLetterPickupAsync(byte[] data)
	{
		if (!LetterPickupRequest.TryParse(data, out var request))
		{
			Log.Debug("event", "[{0}] 0x7B ignorado ({1} B, tipo {2})", Slot, data.Length, (data.Length != 0) ? data[0] : (-1));
			return;
		}
		(byte, LetterState)? tuple = await _server.ClaimEventLetterAsync(this, request.DropId);
		if (tuple.HasValue)
		{
			(byte, LetterState) valueOrDefault = tuple.GetValueOrDefault();
			SendEncryptedFrame(LetterEventFrames925.Letter(valueOrDefault.Item1));
			SendEncryptedFrame(LetterEventFrames925.State(valueOrDefault.Item2));
		}
	}

	internal async Task ResendLetterEvent925Async()
	{
		SendEncryptedFrame(LimitedSaleFrames.EventConfig(_server.CurrentEventFlags()));
		await SendLetterState925Async();
	}

	internal async Task ResendLetterReset925Async()
	{
		await SendLetterState925Async();
		SendEncryptedFrame(EventPointFrames925.Balance(0u));
	}

	private async Task SendLetterState925Async()
	{
		if (_server.LetterEventActive)
		{
			LetterState? letterState = await _server.Db.LoadLetterStateAsync(GameInfoId);
			if (letterState.HasValue)
			{
				SendEncryptedFrame(LetterEventFrames925.State(letterState.Value));
				Log.Info("event", "[{0}] estado de letras: puntos {1}, letras 0x{2:X}", Slot, letterState.Value.Points, letterState.Value.Letters);
			}
		}
	}

	private async Task SendLimitedSale925Async()
	{
		SendEncryptedFrame(LimitedSaleFrames.EventConfig(_server.CurrentEventFlags()));
		SendEventSwitches925();
		await SendEventBlock2Async(lobbyEntry: true);
		await SendEventBlock3Async(lobbyEntry: true);
		await SendPowerPackDaily925Async();
		await SendLetterState925Async();
		await SendLimitedSaleStateAsync();
	}

	internal async Task SendLimitedSaleStateAsync()
	{
		LimitedSaleSchedule schedule = _server.LimitedSale;
		SendEncryptedFrame(LimitedSaleFrames.State(0, 0u));
		if (!(schedule == null) && schedule.IsOpen(DateTime.Now))
		{
			await SendLimitedSaleItemsAsync(schedule);
			SendEncryptedFrame(LimitedSaleFrames.State(1, LimitedSaleRules.EndMarker(schedule.End)));
		}
	}

	private async Task SendLimitedSaleItemsAsync(LimitedSaleSchedule schedule)
	{
		Dictionary<int, int> sold = await _server.Db.LoadLimitedSaleSoldAsync(schedule.Start);
		ClientSession clientSession = this;
		List<LimitedSaleItem> list = new List<LimitedSaleItem>();
		list.AddRange(LimitedSaleRules.Items(schedule, sold));
		clientSession.SendEncryptedFrame(LimitedSaleFrames.Items(new _003C_003Ez__ReadOnlyList<LimitedSaleItem>(list)));
	}

	internal async Task HandleLimitedSaleList925Async()
	{
		SendEncryptedFrame(LimitedSaleFrames.ListResult(0));
		LimitedSaleSchedule limitedSale = _server.LimitedSale;
		if (limitedSale != null && limitedSale.IsOpen(DateTime.Now))
		{
			await SendLimitedSaleItemsAsync(limitedSale);
		}
	}

	internal async Task HandleLimitedSaleRecount925Async(byte[] data)
	{
		byte status = 1;
		try
		{
			if (data.Length >= 2)
			{
				ushort itemId = BinaryPrimitives.ReadUInt16LittleEndian(data);
				LimitedSaleSchedule limitedSale = _server.LimitedSale;
				LimitedSaleOffer offer = limitedSale?.Find(itemId);
				if (limitedSale == null || offer == null)
				{
					Log.Warn("shop", "[{0}] 0xD9 recuento de {1}, que no está en la venta limitada", Slot, itemId);
				}
				else
				{
					SendEncryptedFrame(LimitedSaleFrames.Recount(itemId, LimitedSaleRules.Remaining(offer, (await _server.Db.LoadLimitedSaleSoldAsync(limitedSale.Start)).GetValueOrDefault(itemId))));
					status = 0;
				}
			}
		}
		finally
		{
			SendEncryptedFrame(LimitedSaleFrames.RecountResult(status));
		}
	}

	private bool TryQuoteLimitedSale(InventoryBuyRequest request, [NotNullWhen(true)] out LimitedSaleClaim? claim, out int price)
	{
		claim = null;
		price = 0;
		LimitedSaleSchedule limitedSale = _server.LimitedSale;
		LimitedSaleRefusal limitedSaleRefusal = LimitedSaleRules.Check(limitedSale, request.ItemId, request.Currency, request.CouponFlag, DateTime.Now);
		if (limitedSaleRefusal != 0)
		{
			Log.Warn("shop", "[{0}] 0x2E venta limitada de {1} rechazada: {2}", Slot, request.ItemId, limitedSaleRefusal);
			SendStorageError((byte)limitedSaleRefusal);
			return false;
		}
		LimitedSaleOffer limitedSaleOffer = limitedSale.Find(request.ItemId);
		claim = new LimitedSaleClaim(limitedSale.Start, limitedSaleOffer.ItemId, limitedSaleOffer.Quantity);
		price = limitedSaleOffer.Price;
		return true;
	}

	internal bool TryHandleLobbyEntry(ushort opcode, byte[] data)
	{
		if (IsLateBattlePacket(opcode))
		{
			Log.Debug("combat", "[{0}] paquete tardío 0x{1:X2} recibido después de salir de la partida", Slot, opcode);
			return true;
		}
		if (opcode == 45 && CharSelectInventoryPrimePolicy.AllowsPanelClose(_charSelectInventoryPrimed, ActiveCharId, InField))
		{
			HandleInventoryLeave();
			return true;
		}
		if (opcode == 54 && CharSelectInventoryPrimePolicy.AllowsFieldListPoll(_charSelectInventoryPrimed, ActiveCharId, InField))
		{
			SendEncryptedFrame(LobbyFrames.GameListEmpty());
			Log.Debug("login", "[{0}] 0x36 FieldList del char-select: lista vacía sin estado de servidor", Slot);
			return true;
		}
		RequestGateResult requestGateResult = WorldRequestGatePolicy.Evaluate(opcode, GameInfoId, ActiveCharId, Status);
		if (!requestGateResult.Allowed)
		{
			Log.Warn("protocol", "[{0}] gate 0x{1:X2} rechazado: acción={2} código={3} status={4}", Slot, opcode, requestGateResult.Action, requestGateResult.Code, Status);
			if (requestGateResult.Action == RequestGateAction.ReplyStatus)
			{
				SendEncryptedFrame(WorldHandlers.Prefix(opcode, new byte[1] { checked((byte)requestGateResult.Code) }));
			}
			else
			{
				Disconnect(requestGateResult.Code);
			}
			return true;
		}
		switch (opcode)
		{
		case 40:
			if (Status == 2)
			{
				HandleEnchantCommitAsync(data);
				return true;
			}
			break;
		case 60:
			if (Status == 2)
			{
				HandleRoomChangeMaster();
				return true;
			}
			break;
		case 61:
			if (Status == 2)
			{
				HandleRoomReady(data);
				return true;
			}
			break;
		case 62:
			if (Status == 2)
			{
				HandleRoomChangeTeam();
				return true;
			}
			break;
		case 63:
			if (Status == 2)
			{
				HandleRoomClose();
				return true;
			}
			break;
		case 64:
			if (Status == 2)
			{
				HandleRoomKick(data);
				return true;
			}
			break;
		case 65:
			if (Status == 2)
			{
				HandleRoomRule925(data);
				return true;
			}
			break;
		case 66:
			if (Status == 2)
			{
				HandleRoomSlotStatus(data);
				return true;
			}
			break;
		case 67:
			if (Status == 2)
			{
				HandleMatchStartAsync();
				return true;
			}
			break;
		case 74:
			if (data.Length >= 1 && data[0] == 2)
			{
				Field field2 = _server.GetField(FieldId);
				if (field2 == null || field2.Mode != 0)
				{
					return false;
				}
				IReadOnlyList<ClientSession> readOnlyList = _server.MarkStageClear(this);
				if (readOnlyList == null)
				{
					Log.Warn("stage", "[{0}] clear rechazado: ejecución de stage ausente o diferente", Slot);
					return true;
				}
				foreach (ClientSession item in readOnlyList)
				{
					item.SendEncryptedFrame(LobbyFrames.StageEndResult(2));
					item.ScheduleLobbyReturnAfterRankAsync();
				}
				Log.Ok("lobby", "[{0}] 0x4A StageClear -> Rank para {1} player(s)", Slot, readOnlyList.Count);
				return true;
			}
			return false;
		case 75:
			if (Volatile.Read(ref _gameClockStarted) == 0)
			{
				InField = true;
				Status = 3;
				CancelLobbyReturnAfterRank();
				ResetFieldPotionUsage();
				StartGameClock();
				Log.Ok("lobby", "[{0}] 0x4b (spawn) -> STAGE; relógio iniciado e payload segue para o relay canônico (udp={1})", Slot, UdpEndpoint?.ToString() ?? "-");
				return false;
			}
			break;
		case 70:
		{
			Field field3 = _server.GetField(FieldId);
			if (field3 == null || field3.Mode != 0)
			{
				return false;
			}
			lock (field3.SyncRoot)
			{
				field3.BroadcastField(70, new byte[1] { FieldSeat });
				FinishStageRun();
				field3.OnPlayerExit(FieldSeat, 0);
				if (field3.CountAlive(0) + field3.CountAlive(1) == 0)
				{
					field3.EndMatch(0);
					field3.BroadcastLobby(LobbyFrames.MatchEnd(2, (field3.Name.Length > 0) ? field3.Name : "asdd"));
				}
			}
			Status = 2;
			CancelLobbyReturnAfterRank();
			Log.Ok("lobby", "[{0}] 0x46 salida del stage -> game room (status=2)", Slot);
			return true;
		}
		case 79:
		{
			Field field = _server.GetField(FieldId);
			if (field == null || field.Mode != 0)
			{
				return false;
			}
			byte b = (byte)((data.Length != 0) ? data[0] : 0);
			Log.Debug("stage", "[{0}] 0x4f causa {1} ignorada no stage v925 (fecha pelo 0x53/0x46)", Slot, b);
			if (b == 7)
			{
				FailStageAfterDeath925Async(field, field.MatchId, Environment.TickCount64);
			}
			return true;
		}
		}
		bool flag;
		switch (opcode)
		{
		case 45:
		case 51:
		case 57:
		case 100:
		case 101:
		case 102:
		case 105:
		case 116:
			return false;
		case 30:
		case 32:
		case 34:
			flag = true;
			break;
		default:
			flag = false;
			break;
		}
		if (flag)
		{
			return false;
		}
		flag = Status == 3;
		if (flag)
		{
			bool flag2;
			switch (opcode)
			{
			case 41:
			case 42:
			case 62:
			case 63:
			case 64:
			case 65:
			case 66:
			case 67:
			case 69:
			case 71:
			case 75:
			case 76:
			case 86:
			case 87:
			case 89:
			case 90:
			case 91:
			case 93:
			case 94:
			case 96:
			case 114:
				flag2 = true;
				break;
			default:
				flag2 = false;
				break;
			}
			flag = flag2;
		}
		if (flag)
		{
			return false;
		}
		if (opcode == 77 || opcode == 61 || opcode == 80)
		{
			Field field4 = _server.GetField(FieldId);
			if (field4 != null)
			{
				_ = field4.Mode;
				return false;
			}
		}
		return false;
	}

	internal void BeginSuccessUdp(byte[] data)
	{
		if (!SuccessUdpRequest.TryParse(data, out var request))
		{
			Log.Warn("udp", "[{0}] 0x0E payload no válido: {1} bytes", Slot, data.Length);
			Disconnect(22);
			return;
		}
		IPEndPoint iPEndPoint = UdpObservedEndpoint ?? NetworkEndpointCodec.Unspecified;
		IPEndPoint iPEndPoint2 = UdpAdvertisedEndpoint ?? iPEndPoint;
		SendEncryptedFrame(LobbyFrames.Endpoints(iPEndPoint, iPEndPoint2));
		SendGameGuardChallengeOnce();
		Log.Ok("udp", "[{0}] SuccessUDP resultado={1}; endpoints {2} / {3}", Slot, request.Result, iPEndPoint, iPEndPoint2);
	}

	internal void BeginCharacterSelect(byte[] data)
	{
		HandleCharacterSelectAsync(data);
	}

	private async Task HandleCharacterSelectAsync(byte[] data)
	{
		if (!CharacterSelectRequest.TryParse(data, out var request))
		{
			Log.Warn("character", "[{0}] 0x14 tamaño no válido: {1}", Slot, data.Length);
			Disconnect(30);
			return;
		}
		if (request.CharacterId == 0)
		{
			Disconnect(30);
			return;
		}
		Quest = null;
		CharacterSelectStatus status = await _server.SelectCharacterAsync(this, request.CharacterId);
		if (status == CharacterSelectStatus.Success)
		{
			await _server.LoadActiveQuestAsync(this);
		}
		if (status != 0)
		{
			SendEncryptedFrame(BuildCharacterSelectAck(status));
			Log.Warn("character", "[{0}] 0x14 char id={1} falló: {2}", Slot, request.CharacterId, status);
			return;
		}
		SendEncryptedFrame(BuildCharacterSelectAck(CharacterSelectStatus.Success));
		if (Quest.HasValue)
		{
			SendEncryptedFrame(QuestFrames925.Sync(Quest));
		}
		ClearCharSelectInventoryPrime();
		InField = true;
		FieldSecondary = true;
		SecondActive = true;
		Status = 2;
		if (!_server.EnterChannelLobby(this))
		{
			Disconnect(7);
			return;
		}
		SendLetterState925Async();
		OnLobbyReachedAsync();
		_activeZonePaintPending = true;
		ScheduleActiveZoneRepaint();
		SendPotionSlotResult(new PotionSlotPurchaseResult(EntitlementPurchaseStatus.Success, 0, 0, PotionSlotCount));
	}

	private byte[] BuildCharacterSelectAck(CharacterSelectStatus status)
	{
		return CharacterSelect925Writer.Build((byte)status, UserId, Fingerprint925, Quest?.QuestId ?? (-1));
	}

	internal void BeginCharacterCreate(byte[] data)
	{
		HandleCharacterCreateAsync(data);
	}

	private async Task HandleCharacterCreateAsync(byte[] data)
	{
		if (!CharacterCreateRequest.TryParse925(data, out var request))
		{
			Disconnect(26);
			return;
		}
		if (request.Class >= 6)
		{
			Disconnect(27);
			return;
		}
		if (request.Slot >= CharacterSlotPolicy.MaximumSlots)
		{
			Disconnect(234);
			return;
		}
		CharacterCreateResult characterCreateResult = await _server.CreateCharacterAsync(this, request.Name, request.Class, request.Slot);
		if (characterCreateResult.Status == CharacterCreateStatus.DualistLevelRequired)
		{
			SendEncryptedFrame(LobbyFrames.CharacterCreateAck(CharacterCreateStatus.InvalidClass, 0));
			SendEncryptedFrame(EffectFrames925.ServerPopup(_server.Config.Dualist.Notice.Replace("{0}", _server.Config.Dualist.RequiredLevel.ToString())));
		}
		else
		{
			SendEncryptedFrame(LobbyFrames.CharacterCreateAck(characterCreateResult.Status, characterCreateResult.Character?.Id ?? 0));
		}
		if (characterCreateResult.Status != 0)
		{
			Log.Warn("character", "[{0}] create nome='{1}' class={2} slot={3} rechazado: {4}", Slot, request.Name, request.Class, request.Slot, characterCreateResult.Status);
		}
	}

	internal void BeginCharacterStateClear(byte[] data)
	{
		HandleCharacterStateClearAsync(data);
	}

	private async Task HandleCharacterStateClearAsync(byte[] data)
	{
		if (!CharacterStateClearRequest.TryParse(data, out var request))
		{
			Disconnect(43);
			return;
		}
		CharacterStateClearResult characterStateClearResult = await _server.ClearCharacterStateAsync(this, request.PaymentType, request.PaymentValue);
		SendEncryptedFrame(LobbyFrames.CharacterStateClearAck(characterStateClearResult));
		if (characterStateClearResult.Status != 0)
		{
			Log.Warn("character", "[{0}] reset char={1} rechazado: {2}", Slot, ActiveCharId, characterStateClearResult.Status);
		}
	}

	internal void BeginCharacterRename(byte[] data)
	{
		HandleCharacterRenameAsync(data);
	}

	private async Task HandleCharacterRenameAsync(byte[] data)
	{
		if (CharacterRename925Request.TryParse(data, out var request2))
		{
			await HandleCharacterRename925Async(request2);
			return;
		}
		if (!CharacterRenameRequest.TryParse(data, out var request))
		{
			Disconnect(44);
			return;
		}
		CharacterRenameResult characterRenameResult = await _server.RenameCharacterAsync(this, request.Name, request.PaymentType, request.PaymentValue);
		SendEncryptedFrame(LobbyFrames.CharacterRenameAck(characterRenameResult));
		if (characterRenameResult.Status == CharacterRenameStatus.Success)
		{
			_server.RecordAchievement(this, AchievementCounterKey.Of(26), 1L);
			return;
		}
		Log.Warn("character", "[{0}] rename char={1} para '{2}' rechazado: {3}", Slot, ActiveCharId, request.Name, characterRenameResult.Status);
	}

	private async Task HandleCharacterRename925Async(CharacterRename925Request request)
	{
		CharacterRenameStatus status = CharacterRenameStatus.Failed;
		await RunStorageMutationAsync(async delegate
		{
			status = await _server.RenameCharacter925Async(this, request.Cell, request.Name);
			if (status == CharacterRenameStatus.Success)
			{
				await ClearConsumedCellAsync(request.Cell);
			}
		}, delegate
		{
		});
		SendEncryptedFrame(LobbyFrames.CharacterRename925Ack(status, request.Name));
		if (status == CharacterRenameStatus.Success)
		{
			_server.RecordAchievement(this, AchievementCounterKey.Of(26), 1L);
			return;
		}
		Log.Warn("character", "[{0}] ChangingName casilla {1} char={2} para '{3}' rechazado: {4}", Slot, request.Cell, ActiveCharId, request.Name, status);
	}

	internal void BeginCharacterDelete(byte[] data)
	{
		HandleCharacterDeleteAsync(data);
	}

	private async Task HandleCharacterDeleteAsync(byte[] data)
	{
		if (!CharacterDeleteRequest.TryParse(data, out var request))
		{
			Disconnect(28);
			return;
		}
		CharacterDeleteResult characterDeleteResult = await _server.DeleteCharacterAsync(this, request.CharacterId, request.DeleteKey);
		SendEncryptedFrame(LobbyFrames.CharacterDeleteAck((byte)characterDeleteResult, LoginCharList?.Clan));
		if (characterDeleteResult == CharacterDeleteResult.Success)
		{
			_server.RecordAchievement(this, AchievementCounterKey.Of(14), 1L);
			return;
		}
		Log.Warn("character", "[{0}] delete char={1} rechazado: {2}", Slot, request.CharacterId, characterDeleteResult);
	}

	internal void BeginBuddyNameChange(byte[] data)
	{
		HandleBuddyNameChangeAsync(data);
	}

	private async Task HandleBuddyNameChangeAsync(byte[] data)
	{
		if (!BuddyNameChangeRequest.TryParse(data, out var request) || !LegacyIdentity.IsValidBuddyName(request.Name))
		{
			Disconnect(32);
			return;
		}
		BuddyNameChangeResult buddyNameChangeResult = await _server.ChangeBuddyNameAsync(this, request.Name);
		byte b = ((buddyNameChangeResult != BuddyNameChangeResult.Success) ? ((byte)1) : ((byte)0));
		SendEncryptedFrame(LobbyFrames.BuddyNameAck(b, request.Name));
		if (b != 0)
		{
			Log.Warn("character", "[{0}] buddyname '{1}' rechazado: {2}", Slot, request.Name, buddyNameChangeResult);
		}
	}

	internal void BeginCharacterTutorialClear(byte[] data)
	{
		if (!CharacterTutorialClearRequest.TryParse(data))
		{
			Disconnect(42);
		}
		else
		{
			_server.MarkTutorialClearAsync(this);
		}
	}

	private bool IsLateBattlePacket(ushort opcode)
	{
		bool flag = Status == 2 && PendingRoomMode != 0;
		if (flag)
		{
			bool flag2 = ((opcode == 70 || opcode == 75 || (uint)(opcode - 79) <= 1u) ? true : false);
			flag = flag2;
		}
		return flag;
	}

	internal void BeginCharacterIdentityLookup(byte[] data)
	{
		HandleCharacterIdentityLookupAsync(data);
	}

	private async Task HandleCharacterIdentityLookupAsync(byte[] data)
	{
		if (!CharacterGetUserNameRequest.TryParse(data, out var request) || !request.IsWithinOriginalLimit)
		{
			Disconnect(41);
			return;
		}
		CharacterIdentityLookupResult characterIdentityLookupResult = await _server.FindCharacterIdentityAsync(request.Value);
		SendEncryptedFrame(LobbyFrames.CharacterIdentityLookup(characterIdentityLookupResult.Status, characterIdentityLookupResult.Identity?.AccountId ?? "", characterIdentityLookupResult.Identity?.BuddyName ?? ""));
		Log.Info("character", "[{0}] identidade de '{1}': status={2} account='{3}'", Slot, request.Value, characterIdentityLookupResult.Status, characterIdentityLookupResult.Identity?.AccountId ?? "");
	}

	public void SendLoginComplete(string field2, string field3, ushort tail)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteCString(field2);
		packetWriter.WriteCString(field3);
		packetWriter.WriteWord(tail);
		packetWriter.WriteInt32(0);
		packetWriter.WriteByte(1);
		SendMessage(2, packetWriter.ToArray());
		Log.Ok("login", "[{0}] LoginComplete enviado (field2='{1}')", Slot, field2);
	}

	public void SendLoginResponse()
	{
		if (UdpKey == 0)
		{
			UdpKey = (uint)RandomNumberGenerator.GetInt32(1, 32768);
		}
		CharList? obj = LoginCharList ?? new CharList();
		CharList charList = obj with
		{
			ServerTimeMarker = ServerTimeMarker,
			UdpSessionKey = UdpKey,
			StageLevelFreeMarker = (StageLevelFreePolicy.IsActive(StageLevelFreeMarker, DateTime.Now) ? StageLevelFreeMarker : 0u)
		};
		byte[] array = LoginCharList925Writer.Build(charList);
		IPAddress iPAddress = Login925Endpoints.Relay(_server.Config.UdpPublicAddress, LocalAddress);
		byte[] array2 = LoginCharList925Writer.BuildAdditional(charList, (ushort)_server.Config.UdpPort2, BagCount, Login925Endpoints.Buddy(_server.Config.Buddy, iPAddress), Refine, IsLadder && _server.LadderEnabled, iPAddress);
		array2[0] = 13;
		byte[] plaintext = CharacterSlots925Writer.Build(charList);
		byte[][] array3 = charList.Chars.Select(CharacterEquipment925Writer.Build).ToArray();
		SendEncryptedFrame(array);
		if (_server.Config.UdpNativeRelayEnabled)
		{
			SendEncryptedFrame(NativeRelay925.ServerRelayModeFrame());
		}
		SendEncryptedFrame(plaintext);
		byte[][] array4 = array3;
		foreach (byte[] plaintext2 in array4)
		{
			SendEncryptedFrame(plaintext2);
		}
		foreach (CharSummary @char in charList.Chars)
		{
			Log.Info("character", "[{0}] P925 char={1} slot={2}: set/armas={3}, joyeria={4}, esfera/disfraz={5}, criaturas={6}, pociones={7}", Slot, @char.CharacterId, @char.Slot, @char.ActiveEquipment.Count((CharacterEquipmentItem i) => i.Slot < 6), @char.ActiveEquipment.Count(delegate(CharacterEquipmentItem i)
			{
				byte slot3 = i.Slot;
				return slot3 >= 6 && slot3 < 10;
			}), @char.ActiveEquipment.Count(delegate(CharacterEquipmentItem i)
			{
				byte slot2 = i.Slot;
				return slot2 >= 10 && slot2 < 14;
			}), @char.ActiveEquipment.Count(delegate(CharacterEquipmentItem i)
			{
				byte slot = i.Slot;
				return slot >= 14 && slot < 17;
			}), @char.ActiveEquipment.Count((CharacterEquipmentItem i) => i.Slot >= 17));
		}
		ScheduleLoginAdditional(array2);
		SendStorageBalances();
		SendEncryptedFrame(PostStampFrames.DailyLimit(3));
		SendGachaTicketsAsync();
		SendLobbyEffectsAsync();
		SendLimitedSale925Async();
		Log.Ok("login", "[{0}] datos de ingreso enviados: 0x0C {1}B ({2} personajes), 0x0D {3}B", Slot, array.Length, charList.Chars.Count, array2.Length);
		ScheduleCharListRelist(array);
		ScheduleCharSelectInventoryPrime();
		ScheduleCharSelectDress();
		LoginActiveSync925.ApplyAtLogin(this);
	}

	private void ScheduleCharSelectDress()
	{
		IReadOnlyList<ActiveZone925Frames.Record> loginActiveZone = LoginActiveZone;
		if (loginActiveZone == null || loginActiveZone.Count <= 0)
		{
			Log.Info("login", "[{0}] char-select sin filas de zona activa: nada que vestir", Slot);
			return;
		}
		int charSelectDressDelayMs = CharSelectDressDelayMs;
		switch (charSelectDressDelayMs)
		{
		case -1:
			Log.Info("login", "[{0}] vestido del char-select omitido (RAKION_V925_CHARSEL_DRESS_MS desactivado)", Slot);
			break;
		case 0:
		{
			int num = PaintCharSelectActiveZone925();
			Log.Ok("login", "[{0}] char-select vestido al instante: {1} frame(s), {2} fila(s)", Slot, num, LoginActiveZone.Count);
			break;
		}
		default:
			Log.Info("login", "[{0}] vestido del char-select: {1} fila(s) de 56 B a los {2} ms", Slot, LoginActiveZone.Count, charSelectDressDelayMs);
			DressCharSelectAsync(charSelectDressDelayMs);
			break;
		}
	}

	private void ScheduleCharSelectInventoryPrime()
	{
		if (CharSelectDressDelayMs != -1)
		{
			Log.Info("login", "[{0}] priming de inventario omitido: RAKION_V925_CHARSEL_DRESS_MS activo", Slot);
			return;
		}
		int charSelectInventoryPrimeDelayMs = CharSelectInventoryPrimeDelayMs;
		switch (charSelectInventoryPrimeDelayMs)
		{
		case -1:
			Log.Info("login", "[{0}] priming de inventario desactivado (RAKION_V925_CHARSEL_PRIME_MS)", Slot);
			break;
		case 0:
			try
			{
				PrimeCharSelectInventory925();
				break;
			}
			catch (Exception ex)
			{
				Log.Warn("login", "[{0}] no se pudo preparar el inventario en el login: {1}", Slot, ex.Message);
				break;
			}
		default:
			Log.Info("login", "[{0}] priming de inventario del char-select a los {1} ms", Slot, charSelectInventoryPrimeDelayMs);
			PrimeCharSelectInventoryAsync(charSelectInventoryPrimeDelayMs);
			break;
		}
	}

	private async Task PrimeCharSelectInventoryAsync(int delayMs)
	{
		try
		{
			await Task.Delay(delayMs);
			if (Connected && Authenticated && ActiveCharId <= 0 && !InField)
			{
				PrimeCharSelectInventory925();
			}
		}
		catch (Exception ex)
		{
			Log.Warn("login", "[{0}] no se pudo preparar el inventario en el login: {1}", Slot, ex.Message);
		}
	}

	private async Task DressCharSelectAsync(int delayMs)
	{
		try
		{
			await Task.Delay(delayMs);
			if (Connected && Authenticated && ActiveCharId <= 0 && !InField)
			{
				int num = PaintCharSelectActiveZone925();
				Log.Ok("login", "[{0}] char-select vestido: {1} frame(s) a los {2} ms (0xE7 parqueo + 0x31 x celda + 0xE7)", Slot, num, delayMs);
			}
		}
		catch (Exception ex)
		{
			Log.Warn("login", "[{0}] no se pudo vestir el char-select: {1}", Slot, ex.Message);
		}
	}

	private void ScheduleLoginAdditional(byte[] frame)
	{
		int loginAdditionalDelayMs = LoginAdditionalDelayMs;
		switch (loginAdditionalDelayMs)
		{
		case -1:
			Log.Info("login", "[{0}] bloque 0x0D omitido (RAKION_V925_LOGIN_0D_DELAY_MS desactivado)", Slot);
			break;
		case 0:
			SendEncryptedFrame(frame);
			SendMaterials925();
			SendLadderLogin925Async();
			break;
		default:
			Log.Info("login", "[{0}] bloque 0x0D {1}B se enviará a los {2} ms", Slot, frame.Length, loginAdditionalDelayMs);
			SendLoginAdditionalAsync(frame, loginAdditionalDelayMs);
			break;
		}
	}

	private async Task SendLoginAdditionalAsync(byte[] frame, int delayMs)
	{
		_ = 2;
		try
		{
			await Task.Delay(delayMs);
			if (Connected && Authenticated && ActiveCharId <= 0 && !InField)
			{
				SendEncryptedFrame(frame);
				SendMaterials925();
				await SendLadderLogin925Async();
				await SendLetterState925Async();
				Log.Ok("login", "[{0}] bloque 0x0D {1}B enviado a los {2} ms (char-select ya creado)", Slot, frame.Length, delayMs);
			}
		}
		catch (Exception ex)
		{
			Log.Warn("login", "[{0}] no se pudo enviar el 0x0D diferido: {1}", Slot, ex.Message);
		}
	}

	private void SendGameGuardChallengeOnce()
	{
		if (Interlocked.Exchange(ref _gameGuardChallengeSent, 1) == 0)
		{
			SendEncryptedFrame(LobbyFrames.GameGuard());
		}
	}

	private void ScheduleCharListRelist(byte[] frame)
	{
		int[] loginRelistDelaysMs = LoginRelistDelaysMs;
		if (loginRelistDelaysMs.Length != 0)
		{
			Log.Info("login", "[{0}] lista 0x0C se reenviará a los {1} ms (refresco del preview)", Slot, string.Join("/", loginRelistDelaysMs));
			RelistCharListAsync(frame, loginRelistDelaysMs);
		}
	}

	private async Task RelistCharListAsync(byte[] frame, int[] delays)
	{
		int num = 0;
		foreach (int target in delays)
		{
			try
			{
				await Task.Delay(target - num);
				num = target;
				if (!Connected || !Authenticated || ActiveCharId > 0 || InField)
				{
					break;
				}
				SendEncryptedFrame(frame);
				Log.Ok("login", "[{0}] lista 0x0C reenviada {1}B a los {2} ms (refresco del preview del char-select)", Slot, frame.Length, num);
			}
			catch (Exception ex)
			{
				Log.Warn("login", "[{0}] no se pudo reenviar la lista 0x0C: {1}", Slot, ex.Message);
				break;
			}
		}
	}

	private void StartGameClock()
	{
		if (Interlocked.Exchange(ref _gameClockStarted, 1) != 0)
		{
			return;
		}
		SnapshotPowerUserBenefits();
		GameSeq = 5;
		Field field = _server.EnsureFieldForSession(this);
		lock (field.SyncRoot)
		{
			if (field.Settled)
			{
				field.ResetMatch();
			}
			if (PendingRoomMode != 0)
			{
				field.Mode = PendingRoomMode;
				field.MapId = PendingRoomMap;
			}
			if (PendingRoomDurationSec != 0)
			{
				field.RoundDurationSec = PendingRoomDurationSec;
			}
			if (PendingRoomRounds != 0)
			{
				field.MaxRounds = PendingRoomRounds;
			}
			if (field.Mode == 0 && !_server.BeginStageRun(this, field))
			{
				return;
			}
			if (PlayerSpawnMatchId != field.MatchId && WorldHandlers.Combat_0x45_SpawnInto(field, FieldSeat, _server.Config.ForceTunneling, this))
			{
				PlayerSpawnMatchId = field.MatchId;
				if (field.Mode != 0 && field.Phase == MatchPhase.Playing)
				{
					byte[] array = WorldServer.StatusResendFrame(field, this);
					if (array != null)
					{
						SendEncryptedFrame(array);
					}
					GameplayStatusBeatMatchId = field.MatchId;
					_server.NoteStatusBeat(field.Id);
				}
				int num = field.ReplayPlayerSpawnsTo(this);
				int num2 = field.ReplayInitialMovementsTo(this);
				_server.Bots.SendMatchSpawnsTo(this, field);
				Log.Info("field", "[{0}] entrada no stage sincronizou {1} spawn(s) e {2} movimento(s) de peer", Slot, num, num2);
			}
		}
		Log.Ok("field", "[{0}] sala aplicada al field {1}: mode={2} map={3} dur={4}s rounds={5}", Slot, field.Id, field.Mode, field.MapId, field.RoundDurationSec, field.MaxRounds);
		if (field.Mode != 0)
		{
			SendLetterState925Async();
		}
		if (field.Mode != 0 && UdpEndpoint != null)
		{
			_server.SendGameplayTick(UdpEndpoint, GameSeq);
			if (!GameplayClockPolicy.SendsPeriodicTick(_server.Config.GameplayClock.TickMode, GameplayClockFeedbackSeen))
			{
				Log.Info("field", "[{0}] tick 1583 periodico suspendido (modo={1}; cliente sin eco del reloj)", Slot, GameplayClockPolicy.FormatMode(_server.Config.GameplayClock.TickMode));
			}
		}
		Log.Ok("field", "[{0}] spawn -> motor de la partida (field {1}, seat {2}, mode {3})", Slot, field.Id, FieldSeat, field.Mode);
	}

	private async Task RefreshProgressAfterStage925Async(bool leveledUp)
	{
		CharSummary charSummary = await _server.ActiveCharacterSummaryAsync(this);
		if ((object)charSummary != null)
		{
			SendEncryptedFrame(EffectFrames925.CharacterProgress(charSummary));
		}
		if (leveledUp)
		{
			SendLevelUp();
		}
		SendStorageBalances();
	}

	private void CancelLobbyReturnAfterRank()
	{
		Interlocked.Increment(ref _lobbyReturnTicket);
	}

	private async Task ScheduleLobbyReturnAfterRankAsync()
	{
		int ticket = Interlocked.Increment(ref _lobbyReturnTicket);
		try
		{
			await Task.Delay(12000, _cts.Token);
		}
		catch (OperationCanceledException)
		{
			return;
		}
		catch
		{
		}
		if (Connected)
		{
			if (Volatile.Read(ref _lobbyReturnTicket) != ticket)
			{
				Log.Info("lobby", "[{0}] regreso al room tras el Rank descartado: ya salió del stage", Slot);
				return;
			}
			InField = true;
			FieldSecondary = true;
			SecondActive = true;
			Status = 2;
			SendEncryptedFrame(LobbyFrames.MatchEnd(2, (PendingRoomName.Length > 0) ? PendingRoomName : "asdd"));
			Log.Ok("lobby", "[{0}] pos-Clasificación (delay) -> 0x44 match-end (volta al game room, sala='{1}')", Slot, (PendingRoomName.Length > 0) ? PendingRoomName : "asdd");
		}
	}

	private async Task OnStageResultAsync(byte[] data)
	{
		Volatile.Write(ref _stageResultTick, Environment.TickCount64);
		int num = data.Length;
		StageResultReport report925;
		StageSettlementResult result925;
		byte ackRank;
		uint ackExp;
		uint ackGold;
		uint num4;
		if (num >= 13 && num <= 20)
		{
			byte b = data[0];
			byte b2 = data[1];
			uint num2 = BitConverter.ToUInt32(data, 4);
			uint num3 = BitConverter.ToUInt32(data, 8);
			report925 = _server.BuildStageResult925(this, b, b2, num2, num3);
			if (report925 == null)
			{
				Log.Warn("stage", "[{0}] 0x53 v925 descartado: stage={1} rank={2} exp={3} gold={4} run={5} stageActivo={6} ({7} bytes)", Slot, b, b2, num2, num3, StageRunId.ToString("N"), ActiveStageId, data.Length);
				return;
			}
			result925 = await _server.ApplyStageResult925Async(this, report925);
			if (result925.Status == StageSettlementStatus.Failed)
			{
				Log.Warn("stage", "[{0}] 0x53 v925 rechazado por el dominio: stage={1} rank={2} exp={3} gold={4}", Slot, report925.StageId, report925.Rank, report925.ReportedExp, report925.ReportedGold);
				return;
			}
			ackRank = ((result925.BestRank > 0) ? result925.BestRank : report925.Rank);
			ackExp = RewardBonusExp(report925.ReportedExp);
			ackGold = RewardBonusGold(report925.ReportedGold);
			if (result925.Status == StageSettlementStatus.Applied)
			{
				IReadOnlyList<CellProgressionChange> stageRunCellChanges = StageRunCellChanges;
				if (stageRunCellChanges != null && stageRunCellChanges.Count > 0)
				{
					num4 = stageRunCellChanges.Max((CellProgressionChange cell) => cell.AppliedExp);
					goto IL_02dc;
				}
			}
			num4 = report925.CellExpSlot1;
			goto IL_02dc;
		}
		Log.Warn("stage", "[{0}] 0x53 longitud no válida: {1} bytes", Slot, data.Length);
		return;
		IL_02dc:
		uint cellExp = num4;
		SendEncryptedFrame(LobbyFrames.StageResultAck925(report925.StageId, ackRank, ackExp, ackGold, cellExp, RewardBuffIcons()));
		if (result925.Status == StageSettlementStatus.Applied)
		{
			await RefreshProgressAfterStage925Async(result925.LevelUps > 0);
			SendCellLevels925();
			await AwardStageLuckyKeyAsync(report925.Rank);
			await AwardStageEventPointsAsync(report925.StageId);
			await AdvanceAfterStageAsync(report925.StageId);
			await _server.DeliverChaosDungeonItemsAsync(this, report925.StageId);
			await OnRoundFinished925Async();
		}
		Log.Ok("stage", "[{0}] 0x53 v925 {1}: stage={2} rank={3} (mejor {4}) exp=+{5} gold=+{6} celda={7}/{8}/{9}", Slot, result925.Status, report925.StageId, report925.Rank, ackRank, ackExp, ackGold, report925.CellExpSlot1, report925.CellExpSlot2, report925.CellExpSlot3);
	}

	internal void BeginFieldGameStagePoint(byte[] data)
	{
		OnStageResultAsync(data);
	}

	private async Task FailStageAfterDeath925Async(Field field, Guid matchId, long deathTick)
	{
		await Task.Delay(2500);
		if (Volatile.Read(ref _stageResultTick) >= deathTick)
		{
			return;
		}
		lock (field.SyncRoot)
		{
			if (field.MatchId != matchId || FieldId != field.Id || Status != 3 || !field.FailStageAfterDeath925(FieldSeat, Environment.TickCount64))
			{
				return;
			}
			field.BroadcastFieldPlaying(74, field.Build0x4a());
		}
		Log.Ok("stage", "[{0}] stage v925 perdido: sin 0x53 {1} ms después de la muerte, ronda cerrada (0x4A motivo {2})", Slot, 2500, (byte)3);
	}

	public void NotifyUdpReady(IPEndPoint observedEndpoint, IPEndPoint advertisedEndpoint, byte endpointIndex)
	{
		if (endpointIndex == 0)
		{
			UdpEndpoint1 = observedEndpoint;
		}
		else
		{
			UdpEndpoint2 = observedEndpoint;
		}
		UdpAdvertisedEndpoint = advertisedEndpoint;
	}

	public void SendLoginError(byte sub)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteByte(12);
		packetWriter.WriteByte(sub);
		SendMessage(3, packetWriter.ToArray());
	}

	internal void SendLoginRewardState(LoginGauge gauge)
	{
		SendEncryptedFrame(LoginRewardFrames925.State(gauge));
	}

	private async Task SendLoginRewardAsync()
	{
		LoginGauge? loginGauge = await _server.Db.AdvanceLoginGaugeAsync(GameInfoId, tick: false, !LoginRewardShown);
		if (loginGauge.HasValue)
		{
			LoginGauge valueOrDefault = loginGauge.GetValueOrDefault();
			LoginRewardShown = true;
			SendLoginRewardState(valueOrDefault);
		}
	}

	internal void BeginLoginRewardClaim925()
	{
		HandleLoginRewardClaimAsync();
	}

	private async Task HandleLoginRewardClaimAsync()
	{
		LoginRewardClaim loginRewardClaim = await _server.ClaimLoginRewardAsync(this);
		if (loginRewardClaim == null)
		{
			SendEncryptedFrame(LoginRewardFrames925.Result(1));
			return;
		}
		if (!loginRewardClaim.Claimed)
		{
			SendEncryptedFrame(LoginRewardFrames925.Result(2));
			SendLoginRewardState(loginRewardClaim.Gauge);
			return;
		}
		Gold = loginRewardClaim.Gold;
		SendEncryptedFrame(LoginRewardFrames925.Result(0, loginRewardClaim.Prize));
		_server.RecordAchievement(this, AchievementCounterKey.Of(15), 1L);
		SendLoginRewardState(loginRewardClaim.Gauge);
		if (loginRewardClaim.Prize.Kind == LoginPrizeKind.Gold)
		{
			SendStorageBalances();
		}
		else if (loginRewardClaim.Prize.Kind == LoginPrizeKind.EventPoints)
		{
			SendEncryptedFrame(EventPointFrames925.Balance(loginRewardClaim.EventPoints));
		}
		Log.Ok("login", "[{0}] premio de la barra de conexión: {1} {2}", Slot, loginRewardClaim.Prize.Kind, (loginRewardClaim.Prize.Kind == LoginPrizeKind.Item) ? loginRewardClaim.Prize.ItemId : loginRewardClaim.Prize.Amount);
	}

	internal async Task HandleLotteryPurchaseAsync(byte[] data)
	{
		if (data.Length < 6)
		{
			Disconnect(231);
			return;
		}
		byte paymentType = data[0];
		if (!LotteryRules.IsPaymentType(paymentType))
		{
			Disconnect(231);
			return;
		}
		LotteryNumbers numbers = new LotteryNumbers(data[1], data[2], data[3], data[4], data[5]);
		if (!HasLotteryFunds(paymentType))
		{
			SendLobby(LotteryFrames.PurchasePrecheck(LotteryPurchaseStatus.InsufficientFunds, Gold, Cash));
			return;
		}
		if (LotteryRules.HasRepeatedNumber(numbers.ToArray()))
		{
			SendLobby(LotteryFrames.PurchasePrecheck(LotteryPurchaseStatus.Rejected, Gold, Cash));
			return;
		}
		if (!(await _lotteryPurchaseLock.WaitAsync(0)))
		{
			SendLobby(LotteryFrames.PurchasePrecheck(LotteryPurchaseStatus.Rejected, Gold, Cash));
			return;
		}
		checked
		{
			try
			{
				LotteryPurchaseResult lotteryPurchaseResult = await _server.PurchaseLotteryTicketAsync(this, paymentType, numbers);
				if (lotteryPurchaseResult.Status == LotteryPurchaseStatus.Success)
				{
					Gold = (uint)lotteryPurchaseResult.Gold;
					Cash = (uint)lotteryPurchaseResult.Cash;
				}
				SendLobby(LotteryFrames.PurchaseResult(lotteryPurchaseResult));
			}
			finally
			{
				_lotteryPurchaseLock.Release();
			}
		}
	}

	internal async Task HandleLotteryPageAsync(byte[] data)
	{
		if (data.Length < 1)
		{
			Disconnect(233);
		}
		else
		{
			SendLobby(LotteryFrames.TicketPage(await _server.LoadLotteryTicketsAsync(this, data[0])));
		}
	}

	private bool HasLotteryFunds(byte paymentType)
	{
		if (paymentType != 0)
		{
			return Cash >= 100;
		}
		return Gold >= 1000;
	}

	internal void SendLuckyKeys(byte type)
	{
		SendEncryptedFrame(EffectFrames925.LuckyKeys(type, LuckyKeys));
	}

	private async Task AwardStageLuckyKeyAsync(byte stageRank)
	{
		if (await _server.AwardStageLuckyKeyAsync(this, stageRank))
		{
			SendLuckyKeys(3);
		}
	}

	private async Task SendMailCount925Async()
	{
		int? num = await _server.Db.CountPendingPresentsAsync(GameInfoId);
		Volatile.Write(ref _mailCount, num.GetValueOrDefault());
		SendMessage(132, MailNotice925.Body(num.GetValueOrDefault()));
	}

	internal void OnMailCount(int count)
	{
		int num = Volatile.Read(ref _mailCount);
		if (num >= 0)
		{
			Volatile.Write(ref _mailCount, count);
			if (MailNotice925.ShouldNotify(num, count))
			{
				SendMessage(132, MailNotice925.Body(count));
			}
		}
	}

	internal void BeginMegaphone925(byte[] data)
	{
		HandleMegaphone925Async(data);
	}

	private async Task HandleMegaphone925Async(byte[] data)
	{
		if (!MegaphoneRequest.TryParse(data, out var request))
		{
			Log.Warn("chat", "[{0}] 0xE9 payload inválido ({1} B)", Slot, data.Length);
			byte slot = (byte)((data.Length != 0) ? data[0] : 0);
			ushort itemId = (ushort)((data.Length >= 3) ? ((ushort)(data[1] | (data[2] << 8))) : 0);
			SendMegaphoneResult(MegaphoneFrames.Status.SyncFailed, slot, itemId);
			return;
		}
		MegaphoneScope? scope = MegaphoneRules.ScopeOf(request.ItemId);
		if (!scope.HasValue)
		{
			SendMegaphoneResult(MegaphoneFrames.Status.SyncFailed, request.Slot, request.ItemId);
			return;
		}
		long now = Environment.TickCount64;
		if (MegaphoneRules.CoolingDown(_lastMegaphoneTicks, now))
		{
			SendMegaphoneResult(MegaphoneFrames.Status.CoolingDown, request.Slot, request.ItemId);
			return;
		}
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation())
		{
			SendMegaphoneResult(MegaphoneFrames.Status.SyncFailed, request.Slot, request.ItemId);
			return;
		}
		try
		{
			await _storageMutationLock.WaitAsync();
			try
			{
				MegaphoneFrames.Status status = await _server.UseMegaphoneAsync(this, request, scope.Value);
				if (status == MegaphoneFrames.Status.Sent)
				{
					_lastMegaphoneTicks = now;
				}
				SendMegaphoneResult(status, request.Slot, request.ItemId);
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	private void SendMegaphoneResult(MegaphoneFrames.Status status, byte slot, ushort itemId)
	{
		SendEncryptedFrame(MegaphoneFrames.Result(status, slot, itemId));
		if (status != 0)
		{
			Log.Warn("chat", "[{0}] 0xE9 megáfono {1} casilla {2} rechazado: {3}", Slot, itemId, slot, status);
		}
	}

	internal void BeginPartCapsule925(byte[] data)
	{
		HandlePartCapsuleAsync(data);
	}

	internal void BeginPostPackage925(byte[] data)
	{
		HandlePostPackageAsync(data);
	}

	internal void BeginAdventurerPackage925(byte[] data)
	{
		HandleAdventurerPackageAsync(data);
	}

	internal void BeginRandomCube925(byte[] data)
	{
		HandleRandomCubeAsync(data);
	}

	private async Task HandlePartCapsuleAsync(byte[] data)
	{
		if (!ItemCellRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0xAB payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(WindowUse925Frames.CapsuleOpened(1, 0, 0));
			return;
		}
		await RunStorageMutationAsync(async delegate
		{
			byte b = await _server.OpenBoxAsync(this, request.Cell, request.ItemId);
			if (b != 0)
			{
				Log.Warn("shop", "[{0}] 0xAB cápsula {1} casilla {2}: estado {3}", Slot, request.ItemId, request.Cell, b);
				Reply(1);
			}
			else
			{
				List<StorageItem> boxItems = await _server.Db.LoadStorageItemsAsync(GameInfoId);
				SetBoxItems(boxItems);
				SendStorageSnapshot925();
				Reply(0);
			}
		}, delegate
		{
			Reply(1);
		});
		void Reply(byte result)
		{
			SendEncryptedFrame(WindowUse925Frames.CapsuleOpened(result, request.Cell, request.ItemId));
		}
	}

	private async Task HandlePostPackageAsync(byte[] data)
	{
		if (!PackageRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0xC5 payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(WindowUse925Frames.PackagePosted(1, 0));
			return;
		}
		await RunStorageMutationAsync(async delegate
		{
			bool flag = request.CharacterId != (uint)ActiveCharId;
			if (!flag)
			{
				flag = !(await _server.PostBoxAsync(this, request.Cell, request.ItemId));
			}
			if (flag)
			{
				Log.Warn("shop", "[{0}] 0xC5 paquete {1} casilla {2} rechazado", Slot, request.ItemId, request.Cell);
				Reply(1);
			}
			else
			{
				await ClearConsumedCellAsync(request.Cell);
				Reply(0);
			}
		}, delegate
		{
			Reply(1);
		});
		void Reply(byte result)
		{
			SendEncryptedFrame(WindowUse925Frames.PackagePosted(result, request.Cell));
		}
	}

	private async Task HandleAdventurerPackageAsync(byte[] data)
	{
		if (!CharacterCellRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0xB9 payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(WindowUse925Frames.AdventurerPackage(1, 0, 0u));
			return;
		}
		await RunStorageMutationAsync(async delegate
		{
			byte b = await _server.UseAdventurerPackageAsync(this, request);
			if (b != 0)
			{
				Log.Warn("shop", "[{0}] 0xB9 casilla {1}: res {2}", Slot, request.Cell, b);
				Reply(b);
			}
			else
			{
				await ClearConsumedCellAsync(request.Cell);
				Reply(0);
			}
		}, delegate
		{
			Reply(1);
		});
		void Reply(byte result)
		{
			SendEncryptedFrame(WindowUse925Frames.AdventurerPackage(result, request.Cell, 1u));
		}
	}

	private Task HandleRandomPointCubeAsync(ItemCellRequest request)
	{
		return RunStorageMutationAsync(async delegate
		{
			var (b, usedAt, _, total) = await _server.UseRandomPointCubeAsync(this, request);
			if (b != 0)
			{
				Log.Warn("shop", "[{0}] 0xCB cubo de puntos {1} casilla {2}: res {3}", Slot, request.ItemId, request.Cell, b);
			}
			SendEncryptedFrame(WindowUse925Frames.CubeUsed(b, request, usedAt, posted: false));
			if (b == 0)
			{
				SendEncryptedFrame(EventPointFrames925.Balance(total));
				await ClearConsumedCellAsync(request.Cell);
			}
		}, delegate
		{
			SendEncryptedFrame(WindowUse925Frames.CubeUsed(1, request, 0u, posted: false));
		});
	}

	private async Task HandleRandomCubeAsync(byte[] data)
	{
		if (!ItemCellRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0xCB payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(WindowUse925Frames.CubeUsed(1, default(ItemCellRequest), 0u, posted: false));
			return;
		}
		if (request.ItemId == 10099)
		{
			await HandleRandomPointCubeAsync(request);
			return;
		}
		await RunStorageMutationAsync(async delegate
		{
			var (b, usedAt) = await _server.UseRandomCubeAsync(this, request);
			if (b != 0)
			{
				Log.Warn("shop", "[{0}] 0xCB cubo {1} casilla {2}: res {3}", Slot, request.ItemId, request.Cell, b);
			}
			SendEncryptedFrame(WindowUse925Frames.CubeUsed(b, request, usedAt, b == 0));
			if (b == 0)
			{
				await ClearConsumedCellAsync(request.Cell);
			}
		}, delegate
		{
			SendEncryptedFrame(WindowUse925Frames.CubeUsed(1, request, 0u, posted: false));
		});
	}

	internal void BeginParsHammer925(byte[] data)
	{
		HandleParsHammer925Async(data);
	}

	private async Task HandleParsHammer925Async(byte[] data)
	{
		if (!ParsHammerRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0x121 payload inválido ({1} B)", Slot, data.Length);
			SendParsHammerResult(ParsHammerStatus.Unusable);
			return;
		}
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation())
		{
			SendParsHammerResult(ParsHammerStatus.Unusable);
			return;
		}
		try
		{
			await _storageMutationLock.WaitAsync();
			try
			{
				ParsHammerDecision parsHammerDecision = await _server.UseParsHammerAsync(this, request);
				if (parsHammerDecision.Status == ParsHammerStatus.Renewed)
				{
					SendStorageSnapshot925();
					SendEncryptedFrame(Shop925Writer.StorageCellCleared(request.HammerSlot));
				}
				else
				{
					Log.Warn("shop", "[{0}] 0x121 Par's hammer {1} casilla {2} sobre {3} casilla {4}: {5}", Slot, request.HammerItemId, request.HammerSlot, request.TargetItemId, request.TargetSlot, parsHammerDecision.Status);
				}
				SendParsHammerResult(parsHammerDecision.Status);
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	private void SendParsHammerResult(ParsHammerStatus status)
	{
		SendEncryptedFrame(ParsHammerFrames.Result(status));
	}

	internal void BeginPostStamp925(byte[] data)
	{
		HandlePostStamp925Async(data);
	}

	private async Task HandlePostStamp925Async(byte[] data)
	{
		if (!PostStampRequest.TryParse(data, out var request))
		{
			Log.Warn("present", "[{0}] 0x9B payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(PostStampFrames.Result(PostStampStatus.Failed, default(PostStampRequest), 0));
			return;
		}
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation())
		{
			SendEncryptedFrame(PostStampFrames.Result(PostStampStatus.Failed, request, 0));
			return;
		}
		try
		{
			await _storageMutationLock.WaitAsync();
			try
			{
				PostStampResult postStampResult = await _server.SendPostAsync(this, request);
				if (postStampResult.Status == PostStampStatus.Sent)
				{
					_server.RecordAchievement(this, AchievementRules.GiftCounter(request.StampId), 1L);
				}
				else
				{
					Log.Warn("present", "[{0}] 0x9B correo de {1} a '{2}' con sello {3} rechazado: {4}", Slot, request.ItemId, request.Recipient, request.StampId, postStampResult.Status);
				}
				SendEncryptedFrame(PostStampFrames.Result(postStampResult.Status, request, postStampResult.UsedToday));
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	internal void BeginPowerPackBuy925(byte[] data)
	{
		HandlePowerPackBuyAsync(data);
	}

	private async Task HandlePowerPackBuyAsync(byte[] data)
	{
		bool flag = data.Length != 0 && data[0] == 1;
		if (Interlocked.Exchange(ref _powerPackBusy, 1) == 1)
		{
			SendEncryptedFrame(PowerPackFrames925.Response(0u, 1));
			return;
		}
		try
		{
			Log.Info("shop", "[{0}] 0x85 Power Pack {1} ({2})", Slot, flag ? "extensión" : "compra", Convert.ToHexString(data));
			PowerPackPurchaseResult powerPackPurchaseResult = await _server.PurchasePowerPackAsync(this);
			SendEncryptedFrame(PowerPackFrames925.Response((powerPackPurchaseResult.Status == 0) ? LimitedSaleRules.EndMarker(powerPackPurchaseResult.Ends) : 0u, powerPackPurchaseResult.Status));
			if (powerPackPurchaseResult.Status != 0)
			{
				Log.Warn("shop", "[{0}] 0x85 Power Pack rechazado: estado {1} (cash={2})", Slot, powerPackPurchaseResult.Status, powerPackPurchaseResult.Cash);
			}
			else
			{
				await SendPowerPackDaily925Async();
			}
		}
		catch (Exception ex)
		{
			Log.Error("shop", "[{0}] 0x85 Power Pack: {1}", Slot, ex.Message);
			SendEncryptedFrame(PowerPackFrames925.Response(0u, 4));
		}
		finally
		{
			Volatile.Write(ref _powerPackBusy, 0);
		}
	}

	internal async Task SendPowerPackDaily925Async()
	{
		if (GameInfoId <= 0)
		{
			return;
		}
		DateTime now = DateTime.Now;
		if (!PowerPackRules.IsActive(PowerPackExpiresAt, now))
		{
			return;
		}
		try
		{
			if ((await _server.Db.DeliverPowerPackDailyAsync(GameInfoId, Today, now)).GetValueOrDefault())
			{
				Log.Ok("shop", "[{0}] {1}: Power Pack, pociones del día al correo", Slot, CharName);
			}
		}
		catch (Exception ex)
		{
			Log.Warn("shop", "[{0}] regalo diario del Power Pack: {1}", Slot, ex.Message);
		}
	}

	internal void BeginInventoryBuyPowerUser(byte[] data)
	{
		HandleBuyPowerUserAsync(data);
	}

	private async Task HandleBuyPowerUserAsync(byte[] data)
	{
		if (IsPowerUserCardUse(data))
		{
			await UsePowerUserCardAsync(data[0], SendPowerUserFailure);
			return;
		}
		if (!PowerUserPurchaseRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0x34 payload inválido ({1} B: {2}); se rechaza sin desconectar", Slot, data.Length, Convert.ToHexString(data));
			SendPowerUserFailure(1);
			SendStorageSnapshot925();
			return;
		}
		if (!TryStartInventoryMutation())
		{
			SendPowerUserFailure(2);
			return;
		}
		Log.Info("shop", "[{0}] 0x34 compra PU modo={1} cupón={2} casilla={3} ({4})", Slot, request.Mode, request.UsesCoupon, request.CouponSlot, Convert.ToHexString(data));
		ShopBuyInProgress = true;
		await _storageMutationLock.WaitAsync();
		try
		{
			PowerUserPurchaseResult powerUserPurchaseResult = await _server.PurchasePowerUserAsync(this, request.Mode, request.UsesCoupon ? ((byte)1) : ((byte)0), (ushort)(request.UsesCoupon ? request.CouponSlot : 0));
			if (powerUserPurchaseResult.Status == PowerUserPurchaseStatus.Success)
			{
				SendPowerUserResponse(powerUserPurchaseResult, PowerUserAckCell(request));
				return;
			}
			SendPowerUserFailure((byte)powerUserPurchaseResult.Status);
			if (request.UsesCoupon)
			{
				SendStorageSnapshot925();
			}
		}
		finally
		{
			_storageMutationLock.Release();
			ShopBuyInProgress = false;
			FinishInventoryMutation();
		}
	}

	private void SendPowerUserResponse(PowerUserPurchaseResult result, byte cell)
	{
		SendLobby(LobbyFrames.PowerUserPurchaseAck(result, cell));
		Log.Ok("shop", "[{0}] 0x34 Power User confirmado: gold={1}, cash={2}, powertime={3}, pontos={4}", Slot, result.Gold, result.Cash, result.PowerTimeMarker, result.PowerLevelPoints);
	}

	private byte PowerUserAckCell(PowerUserPurchaseRequest request)
	{
		if (request.UsesCoupon)
		{
			return checked((byte)request.CouponSlot);
		}
		int num = BoxItems.IndexOf(0);
		return (byte)((num >= 0) ? ((uint)num) : 0u);
	}

	private void SendPowerUserFailure(byte status)
	{
		PowerUserPurchaseResult result = new PowerUserPurchaseResult((PowerUserPurchaseStatus)status);
		SendLobby(LobbyFrames.PowerUserPurchaseAck(result, 0));
		Log.Warn("shop", "[{0}] 0x34 Power User recusado (status={1})", Slot, status);
	}

	internal async Task HandleStatAllocationAsync(byte statIndex, int amount = 1)
	{
		StatAllocationResult statAllocationResult = await _server.AllocateStatAsync(this, statIndex, amount);
		if (statAllocationResult.Status != 0)
		{
			SendStatAllocationFailure(statAllocationResult.Status);
		}
		else
		{
			SendLobby(Shop925Writer.StatAllocationResult(0, statIndex, statAllocationResult.Stat, statAllocationResult.LevelPoints, statAllocationResult.PowerLevelPoints, statAllocationResult.StatBuff));
		}
	}

	private void SendStatAllocationFailure(byte status)
	{
		SendLobby(Shop925Writer.StatAllocationResult(status, 0, 0, 0, 0, 0));
	}

	internal bool PowerUserActiveAt(DateTime now)
	{
		if (PuActive)
		{
			if (PuExpiresAt.HasValue)
			{
				return PuExpiresAt > now;
			}
			return true;
		}
		return false;
	}

	internal void SnapshotPowerUserBenefits()
	{
		DateTime now = DateTime.Now;
		bool flag = PowerUserActiveAt(now);
		_matchExpMultiplier = (flag ? _server.PuConfig.EffectiveExpMult(now) : 1.0);
		_matchGoldMultiplier = (flag ? _server.PuConfig.EffectiveGoldMult(now) : 1.0);
		_matchPowerUserSnapshot = true;
		Log.Debug("shop", "[{0}] snapshot PU de la partida: activo={1} exp×{2} gold×{3}", Slot, flag, _matchExpMultiplier, _matchGoldMultiplier);
	}

	internal void RefreshPowerUserExpiration(DateTime? expiresAt, DateTime now)
	{
		bool puActive = PuActive;
		bool num = PuExpiresAt != expiresAt;
		PuExpiresAt = expiresAt;
		PuActive = expiresAt.HasValue && expiresAt > now;
		ExpBonusActive = PuActive;
		if (num)
		{
			Log.Debug("shop", "[{0}] vigencia de Power User recargada: {1}", Slot, expiresAt?.ToString("O") ?? "-");
		}
		if (puActive && !PuActive)
		{
			Log.Info("shop", "[{0}] Power User venció durante la sesión", Slot);
		}
		else if (!puActive && PuActive)
		{
			Log.Info("shop", "[{0}] Power User ativado durante la sesión", Slot);
		}
	}

	public uint RewardBonusExp(uint exp)
	{
		return StageJewelryBonus.Apply(exp, EffectiveExpMultiplier(DateTime.Now), EquippedJewelryBonus().Exp + PackBonus().Exp + CreatureCombo().Exp + _server.ScheduleExpPercent(DateTime.Now));
	}

	public uint RewardBonusGold(uint gold)
	{
		return StageJewelryBonus.Apply(gold, EffectiveGoldMultiplier(DateTime.Now), EquippedJewelryBonus().Gold + PackBonus().Gold + CreatureCombo().Gold + _server.ScheduleGoldPercent(DateTime.Now));
	}

	public StageBuffIcons RewardBuffIcons()
	{
		DateTime now = DateTime.Now;
		return StageBuffIcons.From(EquippedJewelryBonus(), PackBonus(), EffectiveExpMultiplier(now), EffectiveGoldMultiplier(now), CreatureCombo().Exp > 0 || _server.ScheduleExpPercent(now) > 0);
	}

	private StageJewelryBonus.Percent PackBonus()
	{
		return TimedEffectRules.StagePercent(Effects, StageLevelFreePolicy.CurrentMinuteMarker(DateTime.Now));
	}

	internal StageJewelryBonus.Percent CreatureCombo()
	{
		return CreatureComboRules.Percent(_server.CreatureCombo, CreatureComboRules.Count(_server.CreatureCombo, EquippedCreatures()));
	}

	private int[] EquippedCreatures()
	{
		int[] array = new int[3];
		for (int i = 0; i < array.Length; i++)
		{
			array[i] = _potionSlot[14 + i];
		}
		return array;
	}

	private StageJewelryBonus.Percent EquippedJewelryBonus()
	{
		int[] array = new int[4];
		for (int i = 0; i < array.Length; i++)
		{
			array[i] = _potionSlot[6 + i];
		}
		return StageJewelryBonus.FromEquipped(array);
	}

	private double EffectiveExpMultiplier(DateTime now)
	{
		if (!_matchPowerUserSnapshot)
		{
			if (!ExpBonusActive)
			{
				return 1.0;
			}
			return _server.PuConfig.EffectiveExpMult(now);
		}
		return _matchExpMultiplier;
	}

	private double EffectiveGoldMultiplier(DateTime now)
	{
		if (!_matchPowerUserSnapshot)
		{
			if (!PuActive)
			{
				return 1.0;
			}
			return _server.PuConfig.EffectiveGoldMult(now);
		}
		return _matchGoldMultiplier;
	}

	private bool IsPowerUserCardUse(byte[] data)
	{
		if (data.Length >= 2 && data[1] == 0 && data[0] < BoxItems.Count)
		{
			return BoxItems[data[0]] == 10000;
		}
		return false;
	}

	private async Task UsePowerUserCardAsync(byte cell, Action<byte> fail)
	{
		if (cell >= BoxItems.Count || BoxItems[cell] != 10000)
		{
			Log.Warn("shop", "[{0}] casilla {1} no contiene la PU Card (actual={2})", Slot, cell, (cell < BoxItems.Count) ? BoxItems[cell] : (-1));
			fail(1);
			SendStorageSnapshot925();
			return;
		}
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation())
		{
			fail(2);
			return;
		}
		ShopBuyInProgress = true;
		await _storageMutationLock.WaitAsync();
		try
		{
			PowerUserPurchaseResult powerUserPurchaseResult = await _server.PurchasePowerUserAsync(this, PuActive ? ((byte)1) : ((byte)0), 1, cell);
			if (powerUserPurchaseResult.Status == PowerUserPurchaseStatus.Success)
			{
				SendPowerUserResponse(powerUserPurchaseResult, cell);
				Log.Ok("shop", "[{0}] PU Card usada en la casilla {1}", Slot, cell);
			}
			else
			{
				fail((byte)powerUserPurchaseResult.Status);
				SendStorageSnapshot925();
			}
		}
		finally
		{
			_storageMutationLock.Release();
			ShopBuyInProgress = false;
			FinishInventoryMutation();
		}
	}

	internal void BeginPresentPeek(byte[] data)
	{
		HandlePresentPeekAsync(data);
	}

	internal void BeginPresentPage(byte[] data)
	{
		HandlePresentPageAsync(data);
	}

	internal void BeginPresentAccept(byte[] data)
	{
		HandlePresentAcceptAsync(data);
	}

	internal void BeginPresentDispose(byte[] data)
	{
		HandlePresentDisposeAsync(data);
	}

	internal void BeginPresentAccept925(byte[] data)
	{
		HandlePresentAccept925Async(data);
	}

	internal void BeginPresentReject925(byte[] data)
	{
		HandlePresentReject925Async(data);
	}

	internal void BeginPresentDetail925(byte[] data)
	{
		HandlePresentDetail925Async(data);
	}

	public async Task<PresentAcceptResult> AcceptPresentIntoStorageAsync(ushort slot, Func<bool, Task<PresentAcceptResult>> persist)
	{
		await _storageMutationLock.WaitAsync();
		try
		{
			bool arg = slot < BoxItems.Count && BoxItems[slot] == 0;
			return ApplyAcceptedPresent(await persist(arg));
		}
		finally
		{
			_storageMutationLock.Release();
		}
	}

	public async Task<PresentAcceptResult> AcceptPresentIntoFreeCellAsync(int cellLimit, Func<ushort, Task<PresentAcceptResult>> persist)
	{
		await _storageMutationLock.WaitAsync();
		try
		{
			int limit = Math.Min(cellLimit, BoxItems.Count);
			for (int cell = 0; cell < limit; cell++)
			{
				PresentAcceptResult presentAcceptResult = await persist(checked((ushort)cell));
				if (presentAcceptResult.Status != PresentAcceptStatus.SlotOccupied)
				{
					return ApplyAcceptedPresent(presentAcceptResult);
				}
			}
			return new PresentAcceptResult(PresentAcceptStatus.SlotOccupied, 0, 0, 0, 0);
		}
		finally
		{
			_storageMutationLock.Release();
		}
	}

	private PresentAcceptResult ApplyAcceptedPresent(PresentAcceptResult result)
	{
		if (result.Status == PresentAcceptStatus.Success)
		{
			SetBoxCell(result.Slot, result.ItemId, result.Level, result.StorageRowId);
			BoxCount[result.Slot] = result.Count;
			SetBoxLimitTime(result.StorageRowId, result.LimitTime, result.PeriodStart);
			SetBoxPosted(result.StorageRowId, result.Posted);
			SetRowAppearance(result.StorageRowId, result.Appearance);
			if (result.Sockets != null)
			{
				SetRowSockets(result.StorageRowId, result.Sockets);
			}
			if (result.Grade != null)
			{
				SetRowGrade(result.StorageRowId, result.Grade);
			}
		}
		return result;
	}

	private async Task HandlePresentAccept925Async(byte[] data)
	{
		if (!Present925Request.TryParse(data, out var request))
		{
			Disconnect(195);
			return;
		}
		List<PresentAccept925Entry> entries = new List<PresentAccept925Entry>(request.Entries.Length);
		(byte Row, int PendingId)[] entries2 = request.Entries;
		for (int i = 0; i < entries2.Length; i++)
		{
			(byte, int) tuple = entries2[i];
			byte row = tuple.Item1;
			int item = tuple.Item2;
			PresentAcceptResult presentAcceptResult = await _server.AcceptPresent925Async(this, item);
			entries.Add(presentAcceptResult.Status switch
			{
				PresentAcceptStatus.Success => new PresentAccept925Entry(row, 0, BoxStorageRecord(presentAcceptResult.Slot)), 
				PresentAcceptStatus.SlotOccupied => new PresentAccept925Entry(row, 4), 
				PresentAcceptStatus.Empty => new PresentAccept925Entry(row, 2), 
				_ => new PresentAccept925Entry(row, 1), 
			});
		}
		SendEncryptedFrame(LobbyFrames.PresentAccept925(entries));
	}

	private async Task HandlePresentReject925Async(byte[] data)
	{
		if (!Present925Request.TryParse(data, out var request))
		{
			Disconnect(196);
			return;
		}
		List<(byte Row, byte Flag)> entries = new List<(byte, byte)>(request.Entries.Length);
		(byte Row, int PendingId)[] entries2 = request.Entries;
		for (int i = 0; i < entries2.Length; i++)
		{
			var (row, pendingId) = entries2[i];
			entries.Add((row, (await _server.DisposePresentAsync(this, pendingId, firstOnly: false)).Status switch
			{
				PresentDisposeStatus.Success => 0, 
				PresentDisposeStatus.Empty => 2, 
				_ => 1, 
			}));
		}
		SendEncryptedFrame(LobbyFrames.PresentReject925(entries));
	}

	private async Task HandlePresentPeekAsync(byte[] data)
	{
		PresentPeekResult presentPeekResult = ((data == null || data.Length < 4) ? new PresentPeekResult(PresentPeekStatus.Empty, 0, 0, 0, 0, 0, 0) : (await _server.PeekPresentAsync(this, BinaryPrimitives.ReadInt32LittleEndian(data))));
		PresentPeekResult result = presentPeekResult;
		SendEncryptedFrame(LobbyFrames.PresentPeek925(result));
	}

	private async Task HandlePresentDetail925Async(byte[] data)
	{
		PresentPeekResult presentPeekResult = ((data == null || data.Length < 4) ? new PresentPeekResult(PresentPeekStatus.Empty, 0, 0, 0, 0, 0, 0) : (await _server.PeekPresentAsync(this, BinaryPrimitives.ReadInt32LittleEndian(data))));
		PresentPeekResult result = presentPeekResult;
		SendEncryptedFrame(LobbyFrames.PresentDetail925(result));
	}

	private async Task HandlePresentPageAsync(byte[] data)
	{
		byte page = (byte)((data != null && data.Length > 0 && data[0] <= 100) ? data[0] : 0);
		SendEncryptedFrame(LobbyFrames.PresentPage(await _server.LoadPresentPageAsync(this, page)));
	}

	private async Task HandlePresentAcceptAsync(byte[] data)
	{
		if (!PresentAcceptRequest.TryParse(data, out var request))
		{
			Disconnect(195);
			return;
		}
		PresentAcceptResult presentAcceptResult = await _server.AcceptPresentAsync(this, request.PendingId, request.Slot);
		PresentAcceptStatus status = presentAcceptResult.Status;
		if (status - 1 <= PresentAcceptStatus.NotFirst)
		{
			Disconnect(197);
			return;
		}
		SendEncryptedFrame(LobbyFrames.PresentAcceptAck(presentAcceptResult));
		if (presentAcceptResult.Status == PresentAcceptStatus.Success)
		{
			SendStorageSnapshot925();
		}
	}

	private async Task HandlePresentDisposeAsync(byte[] data)
	{
		if (!PresentDisposeRequest.TryParse(data, out var request))
		{
			Disconnect(196);
			return;
		}
		PresentDisposeResult presentDisposeResult = await _server.DisposePresentAsync(this, request.PendingId);
		PresentDisposeStatus status = presentDisposeResult.Status;
		if (status - 1 <= PresentDisposeStatus.NotFirst)
		{
			Disconnect(198);
		}
		else
		{
			SendEncryptedFrame(LobbyFrames.PresentDisposeAck(presentDisposeResult));
		}
	}

	internal void BeginQuestInfo925()
	{
		SendEncryptedFrame(QuestFrames925.Sync(Quest));
	}

	internal void BeginQuestAbandon925()
	{
		HandleQuestAbandon925Async();
	}

	internal void BeginQuestReward925()
	{
		HandleQuestReward925Async();
	}

	private Task HandleQuestScrollUseAsync(ItemUseRequest request)
	{
		return RunStorageMutationAsync(async delegate
		{
			QuestScrollOutcome outcome = await _server.UseQuestScrollAsync(this, request.Slot, request.ItemId);
			if (await ConsumedAsync(outcome.Quest.HasValue, request.Slot, request.ItemId, outcome.Status))
			{
				SendItemUseResult(0);
				SendEncryptedFrame(QuestFrames925.Registered(outcome.Quest.Value));
			}
		}, delegate
		{
			SendItemUseResult(1);
		});
	}

	private async Task HandleQuestAbandon925Async()
	{
		bool flag = await _server.AbandonQuestAsync(this);
		SendEncryptedFrame(QuestFrames925.Abandoned((!flag) ? ((byte)1) : ((byte)0)));
		Log.Info("quest", "[{0}] 0xDE abandonar misión: {1}", Slot, flag ? "hecho" : "falló");
	}

	private async Task HandleQuestReward925Async()
	{
		byte levelBefore = CharLevel;
		if (!(await _server.ClaimQuestRewardAsync(this)))
		{
			Log.Warn("quest", "[{0}] 0xE0 premio rechazado (misión {1})", Slot, Quest?.QuestId ?? (-1));
			SendEncryptedFrame(QuestFrames925.Sync(Quest));
			return;
		}
		SendEncryptedFrame(QuestFrames925.RewardDelivered());
		CharSummary charSummary = await _server.ActiveCharacterSummaryAsync(this);
		if ((object)charSummary != null)
		{
			SendEncryptedFrame(EffectFrames925.CharacterProgress(charSummary));
		}
		if (CharLevel > levelBefore)
		{
			SendLevelUp();
		}
		SendStorageBalances();
	}

	private async Task HandleRCashItemUseAsync(ItemUseRequest request)
	{
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation())
		{
			SendItemUseResult(1);
			return;
		}
		try
		{
			await _storageMutationLock.WaitAsync();
			try
			{
				RCashRedeemResult rCashRedeemResult = await _server.RedeemRCashItemAsync(this, request.Slot, request.ItemId);
				if (!rCashRedeemResult.Success)
				{
					Log.Warn("shop", "[{0}] 0xD6 objeto de R.Cash {1} casilla {2} rechazado", Slot, request.ItemId, request.Slot);
					SendItemUseResult(1);
				}
				else
				{
					SendEncryptedFrame(Shop925Writer.StorageCellCleared(request.Slot));
					SendEncryptedFrame((rCashRedeemResult.Reward.RCash > 0) ? RCashFrames.Received((uint)rCashRedeemResult.Reward.RCash) : RCashFrames.GoldWonFrame((uint)rCashRedeemResult.Reward.Gold));
					SendItemUseResult(0);
					SendStorageBalances();
				}
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	internal void BeginDissolve925(byte[] data)
	{
		RunRefineMutationAsync(208, data, async delegate(RefineItemRequest request)
		{
			RefineOutcome refineOutcome = await _server.DissolveAsync(this, request);
			SendEncryptedFrame(RefineFrames.Dissolve(refineOutcome.Result, request.Cell, Refine.Points, Refine.Rolls));
			if (refineOutcome.Result == 0)
			{
				SendStorageSnapshot925();
				SendEncryptedFrame(Shop925Writer.StorageCellCleared(request.Cell));
			}
		}, (RefineItemRequest request) => RefineFrames.Dissolve(1, request.Cell, Refine.Points, Refine.Rolls));
	}

	internal void BeginRandomRoll925(byte[] data)
	{
		RunRefineMutationAsync(209, data, async delegate(RefineItemRequest request)
		{
			RefineOutcome refineOutcome = await _server.RollRandomEnchantAsync(this, request);
			SendEncryptedFrame(RefineFrames.Roll(refineOutcome.Result, refineOutcome.Level, Refine.Rolls));
		}, (RefineItemRequest _) => RefineFrames.Roll(1, 0, Refine.Rolls));
	}

	internal void BeginRandomDecide925(byte[] data)
	{
		RunRefineMutationAsync(211, data, async delegate(RefineItemRequest request)
		{
			RefineOutcome refineOutcome = await _server.DecideRandomEnchantAsync(this, request);
			uint recordValue = ((refineOutcome.Result == 0) ? BoxStorageRecord(request.Cell).Count : 0u);
			SendEncryptedFrame(RefineFrames.Decide(refineOutcome.Result, request, refineOutcome.Level, recordValue));
			if (refineOutcome.Result == 0)
			{
				SendStorageSnapshot925();
			}
		}, (RefineItemRequest request) => RefineFrames.Decide(1, request, 0, 0u));
	}

	internal void BeginDecompose925(byte[] data)
	{
		RunRefineMutationAsync(318, data, async delegate(RefineItemRequest request)
		{
			DecomposeOutcome decomposeOutcome = await _server.DecomposeAsync(this, request);
			SendEncryptedFrame(RefineFrames.Decompose(decomposeOutcome.Result, request.Cell));
			if (decomposeOutcome.Result == 0)
			{
				SendEncryptedFrame(RefineFrames.Materials(1, Refine.Materials, decomposeOutcome.Gained));
				SendStorageSnapshot925();
				SendEncryptedFrame(Shop925Writer.StorageCellCleared(request.Cell));
			}
		}, (RefineItemRequest request) => RefineFrames.Decompose(1, request.Cell));
	}

	internal void BeginDevelop925(byte[] data)
	{
		if (data.Length < 2)
		{
			Log.Warn("refine", "[{0}] 0x13D payload inválido ({1} B)", Slot, data.Length);
			return;
		}
		ushort itemId = BinaryPrimitives.ReadUInt16LittleEndian(data);
		RunStorageMutationAsync(async delegate
		{
			byte b = await _server.DevelopAsync(this, itemId);
			SendEncryptedFrame(RefineFrames.Develop(b));
			if (b == 0)
			{
				SendMaterials925();
			}
		}, delegate
		{
			SendEncryptedFrame(RefineFrames.Develop(1));
		});
	}

	private Task HandleRandomMaterialUseAsync(ItemUseRequest request)
	{
		return RunStorageMutationAsync(async delegate
		{
			DecomposeOutcome outcome = await _server.OpenRandomMaterialAsync(this, request.Slot, request.ItemId);
			if (await ConsumedAsync(outcome.Result == 0, request.Slot, request.ItemId, 1))
			{
				SendEncryptedFrame(RefineFrames.Materials(1, Refine.Materials, outcome.Gained));
				SendItemUseResult(0);
			}
		}, delegate
		{
			SendItemUseResult(1);
		});
	}

	internal void SendMaterials925()
	{
		SendEncryptedFrame(RefineFrames.Materials(4, Refine.Materials, Array.Empty<int>()));
	}

	internal void ResetRandomEnchant925()
	{
		PendingRandomEnchant = null;
	}

	private async Task RunRefineMutationAsync(ushort opcode, byte[] data, Func<RefineItemRequest, Task> run, Func<RefineItemRequest, byte[]> rejected)
	{
		Func<RefineItemRequest, Task> run2 = run;
		Func<RefineItemRequest, byte[]> rejected2 = rejected;
		if (!RefineItemRequest.TryParse(data, out var request))
		{
			Log.Warn("refine", "[{0}] 0x{1:X} payload inválido ({2} B)", Slot, opcode, data.Length);
		}
		else
		{
			await RunStorageMutationAsync(() => run2(request), delegate
			{
				SendEncryptedFrame(rejected2(request));
			});
		}
	}

	private async Task RunStorageMutationAsync(Func<Task> run, Action rejected)
	{
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation())
		{
			rejected();
			return;
		}
		try
		{
			await _storageMutationLock.WaitAsync();
			try
			{
				await run();
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	internal byte[] BuildRoomPlayerBlock925(ushort roomWord)
	{
		byte[] array = new byte[1288];
		int[] array2 = ActiveWireLevels();
		int[] array3 = ActiveWireCounts();
		int[] array4 = ActiveAppearances();
		EquipmentBridge925.RowDetail[] array5 = ActiveDetails();
		for (int i = 0; i < 23; i++)
		{
			if (_potionSlot[i] != 0)
			{
				EquipmentBridge925.WriteRow(array.AsSpan(i * 56, 56), i, _potionSlot[i], array2[i], array3[i], array4[i], array5[i]);
			}
		}
		(string Name, ClanEmblem Emblem) tuple = SeatClan();
		string item = tuple.Name;
		ClanEmblem item2 = tuple.Emblem;
		LadderRecord ladder = Ladder;
		RoomPlayerBlock925.Identity who = (IsLadder ? new RoomPlayerBlock925.Identity(CharName, item, CharClass, ladder.Level, item2, ladder.Level, ladder.RankSymbol) : new RoomPlayerBlock925.Identity(CharName, item, CharClass, CharLevel, item2, 0, 0));
		IPEndPoint udpObservedEndpoint = UdpObservedEndpoint;
		byte[] array6 = RoomPlayerBlock925.Build(roomWord, who, udpObservedEndpoint, UdpAdvertisedEndpoint ?? udpObservedEndpoint, array);
		if (FieldObserver)
		{
			array6[6] = 1;
		}
		else if (IsGm && !IsLadder)
		{
			array6[6] = 52;
		}
		return array6;
	}

	internal byte[] BuildPlayerInfo925(KillRanking kills = default(KillRanking))
	{
		byte[][] array = new byte[17][];
		int[] array2 = ActiveWireLevels();
		int[] array3 = ActiveWireCounts();
		int[] array4 = ActiveAppearances();
		EquipmentBridge925.RowDetail[] array5 = ActiveDetails();
		for (int i = 0; i < array.Length; i++)
		{
			if (_potionSlot[i] != 0)
			{
				array[i] = new byte[56];
				EquipmentBridge925.WriteRow(array[i], i, _potionSlot[i], array2[i], array3[i], array4[i], array5[i]);
			}
		}
		return PlayerInfoFrames925.Info(new PlayerInfoFrames925.Profile(CharName, ClanName, CharClass, CharLevel, Advance, Effects, kills), array);
	}

	internal void SendRoomRoster925(Field field, PlayerRec self)
	{
		PlayerRec[] slots = field.Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec != self && playerRec.Occupied && (playerRec.Bot != null || playerRec.Session != null))
			{
				SendMessage(56, RoomRosterFrames.PlayerJoined925(field, playerRec, selfView: false));
			}
		}
		SendMessage(56, RoomRosterFrames.PlayerJoined925(field, self, selfView: true));
	}

	private PacketWriter WriteRoomEndpoint(PacketWriter writer)
	{
		IPEndPoint udpObservedEndpoint = UdpObservedEndpoint;
		IPEndPoint iPEndPoint = UdpAdvertisedEndpoint ?? udpObservedEndpoint;
		NetworkEndpointCodec.WritePort(writer, udpObservedEndpoint?.Port ?? 0);
		writer.WriteBytes(udpObservedEndpoint?.Address.MapToIPv4().GetAddressBytes() ?? new byte[4]);
		NetworkEndpointCodec.WritePort(writer, iPEndPoint?.Port ?? 0);
		return writer;
	}

	private void HandleRoomRule925(byte[] data)
	{
		Field field = _server.GetField(FieldId);
		if (field == null || field.Master != this)
		{
			return;
		}
		Log.Info("room", "[{0}] sala {1}: 0x41 v925 {2}B opciones={3}", Slot, field.Id, data.Length, Convert.ToHexString(data.AsSpan(Math.Min(251, data.Length))));
		if (!RoomCreationCompatibility.TryReadRuleV925(data, out RoomCreationOptions options) || string.IsNullOrWhiteSpace(options.Name))
		{
			Log.Warn("room", "[{0}] sala {1}: 0x41 v925 inválido; se ignora sin desconectar", Slot, field.Id);
			return;
		}
		ClientSession[] array2;
		lock (field.SyncRoot)
		{
			field.Name = options.Name;
			field.Password = options.Password;
			field.Description = options.Description;
			if (field.Mode != 0 && options.MapId >= 200 && BattleWorldCatalog.Supports(options.MapId))
			{
				field.MapId = options.MapId;
			}
			field.CreateRecord925 = RoomCreationCompatibility.MergeRuleRecordV925(field.CreateRecord925, data);
			byte[] array = RoomCreationCompatibility.RuleEchoV925(data);
			ApplyRuleOptions(field, data, array);
			field.ResetLobbyReady();
			field.BroadcastField(65, array);
			array2 = field.Players.ToArray();
		}
		ClientSession[] array3 = array2;
		for (int i = 0; i < array3.Length; i++)
		{
			array3[i].ApplyRoomConfiguration(field);
		}
		Log.Ok("room", "[{0}] sala {1}: opciones v925 '{2}' map={3}", Slot, field.Id, field.Name, field.MapId);
	}

	private void ApplyRuleOptions(Field field, byte[] data, byte[] echo)
	{
		if (!RoomRuleOptions925.TryRead(data, out var options))
		{
			return;
		}
		RoomRuleOptions925.Options options2 = RoomRuleOptions925.Current(field);
		RoomRuleOptions925.Options options3 = ((field.Mode == 0) ? options2 with
		{
			Kind = RoomRuleOptions925.SanitizeKind(options.Kind, options2.Kind, SuperModeAllowed)
		} : RoomRuleOptions925.Sanitize(options, options2, SuperModeAllowed));
		RoomRuleOptions925.Apply(field, options3);
		if (field.Mode == 0)
		{
			RoomRuleOptions925.WriteKind(field.CreateRecord925, echo, options3.Kind);
			return;
		}
		RoomRuleOptions925.MergeInto(field.CreateRecord925, options3);
		RoomRuleOptions925.WriteWire(echo, options3);
		if (options3 != options)
		{
			Log.Warn("room", "sala {0}: reglas pedidas {1} ajustadas a {2}", field.Id, options, options3);
		}
	}

	private void EnforceRoomKind925(byte[] record)
	{
		int num = 260;
		if (record.Length > num)
		{
			byte b = RoomRuleOptions925.SanitizeKind(record[num], 1, SuperModeAllowed);
			if (b != record[num])
			{
				Log.Warn("room", "[{0}] tipo de sala {1} pedido sin evento ni Power User; se crea como Basic", Slot, record[num]);
				record[num] = b;
			}
		}
	}

	internal void BeginFieldList(byte[] data)
	{
		HandleRoomList(data);
	}

	internal void BeginFieldEnter(byte[] data)
	{
		HandleRoomJoin(data);
	}

	internal void BeginFieldQuickEnter()
	{
		HandleRoomQuickJoin();
	}

	internal void BeginFieldCreate(byte[] data)
	{
		Interlocked.Exchange(ref _gameClockStarted, 0);
		HandleRoomCreate(data);
	}

	private void HandleRoomList(byte[] data)
	{
		PacketReader packetReader = new PacketReader(data);
		if (!packetReader.CanRead(10))
		{
			Disconnect(72);
			return;
		}
		byte b = packetReader.Byte();
		ushort num = packetReader.UInt16();
		if (b > 10)
		{
			Disconnect(72);
			return;
		}
		bool flag = packetReader.Byte() != 0;
		byte b2 = 0;
		for (byte b3 = 0; b3 < 5; b3++)
		{
			if (packetReader.Byte() != 0)
			{
				b2 |= (byte)(1 << (int)b3);
			}
		}
		bool flag2 = packetReader.Byte() != 0;
		RoomListQuery query = (_roomListQuery = RoomListQuery.FromRequest(b, num, flag, b2, flag2));
		RoomListSnapshot[] array = _server.ListJoinableFields(this, query);
		SendEncryptedFrame(LobbyFrames.GameList(array));
		Log.Info("room", "[{0}] lista cursor={1} dir={2} max={3} modos=0x{4:x2} available={5} -> {6} sala(s)", Slot, num, flag ? "next" : "prev", b, b2, !flag2, array.Length);
	}

	private void HandleRoomCreate(byte[] data)
	{
		Log.Debug("room", "[{0}] solicitud de crear sala: payload={1} bytes", Slot, data.Length);
		_roomCreatePayload = data;
		if (IsLadder)
		{
			SendRoomCreateAck(0, 1);
			return;
		}
		EnforceRoomKind925(data);
		if (RoomCreationCompatibility.FillClanWarName925(data, ClanName))
		{
			Log.Info("room", "[{0}] guerra de clanes sin nombre: se usa el del clan", Slot);
		}
		Log.Info("room", "[{0}] crear sala v925: payload={1}B hex={2}", Slot, data.Length, Convert.ToHexString(data));
		if (TryParseRoomCreation(data, out RoomCreationOptions options) && ValidateRoomCreation(options))
		{
			Log.Debug("room", "[{0}] opciones: map={1} mode={2} rounds={3} duration={4}s frag={5} levels={6}-{7} range={8}", Slot, options.MapId, options.Mode, options.Rounds, options.DurationSeconds, options.FragLimit, options.MinLevel, options.MaxLevel, options.LevelRangeCode);
			RoomCreationOptions roomCreationOptions = RoomCreationCompatibility.NormalizeV925(options);
			if (roomCreationOptions.Mode == 0 && !roomCreationOptions.CapacityOverride.HasValue)
			{
				roomCreationOptions = roomCreationOptions with
				{
					CapacityOverride = _server.StageMaxPlayers(roomCreationOptions.MapId)
				};
			}
			ApplyPendingRoomCreation(roomCreationOptions);
			if (roomCreationOptions.Mode == 0)
			{
				HandleStageRoomCreate(roomCreationOptions);
			}
			else
			{
				HandleCompetitiveRoomCreate(roomCreationOptions);
			}
		}
	}

	private bool TryParseRoomCreation(byte[] data, out RoomCreationOptions options)
	{
		if (RoomCreationCompatibility.TryParseV925(data, out options))
		{
			return true;
		}
		Log.Warn("room", "[{0}] solicitud v925 inválida: tamaño/campos de texto incorrectos; recibido={1}", Slot, data.Length);
		Disconnect(86);
		return false;
	}

	private void HandleStageRoomCreate(RoomCreationOptions options)
	{
		Field field;
		try
		{
			field = _server.CreateField(options, this);
		}
		catch (InvalidOperationException ex)
		{
			Log.Warn("room", "[{0}] falló al crear sala de stage: {1}", Slot, ex.Message);
			SendRoomCreateAck(0, 1);
			return;
		}
		field.CreateRecord925 = _roomCreatePayload;
		SendRoomCreateAck(FieldSeat, 0);
		ApplyRoomConfiguration(field);
		SendRoomJoinDetail(field, string.Empty, field.Mode == 0);
		Log.Ok("room", "[{0}] creó una sala de stage field={1} stage={2} cap={3}", Slot, field.Id, options.MapId, field.MaxPlayers);
	}

	private void HandleCompetitiveRoomCreate(RoomCreationOptions options)
	{
		Field field;
		try
		{
			field = _server.CreateField(options, this);
		}
		catch (InvalidOperationException ex)
		{
			Log.Warn("room", "[{0}] falló al crear sala: {1}", Slot, ex.Message);
			SendRoomCreateAck(0, 1);
			return;
		}
		field.CreateRecord925 = _roomCreatePayload;
		SendRoomCreateAck(FieldSeat, 0);
		ApplyRoomConfiguration(field);
		SendRoomJoinDetail(field, string.Empty, includeModeZeroAck: false);
		_server.AnnounceClanWar(field, this);
		Log.Ok("room", "[{0}] creó la sala {1} '{2}' mode={3} map={4} cap={5}", Slot, field.Id, field.Name, field.Mode, field.MapId, field.MaxPlayers);
		ReadOnlySpan<byte> readOnlySpan = FieldInfoFrames.Options925(field);
		Log.Debug("room", "[{0}] sala {1} opciones={2} modoBasico={3}", Slot, field.Id, Convert.ToHexString(readOnlySpan), EquipmentCombatRules.IsBasicMode(readOnlySpan));
	}

	private bool ValidateRoomCreation(RoomCreationOptions options)
	{
		if (options.Mode > 4 && options.Mode != 9)
		{
			Log.Warn("room", "[{0}] v925 pidió un modo no soportado ({1}); se rechaza solo la sala", Slot, options.Mode);
			SendRoomCreateAck(0, 1);
			return false;
		}
		if (string.IsNullOrWhiteSpace(options.Name))
		{
			Log.Warn("room", "[{0}] v925 pidió crear una sala sin nombre; se rechaza solo la sala", Slot);
			SendRoomCreateAck(0, 1);
			return false;
		}
		return true;
	}

	private void SendRoomCreateAck(ushort seat, byte status)
	{
		SendEncryptedFrame(LobbyFrames.RoomCreateAck925(seat, status, BuildRoomCreateSignature(status), (status == 0) ? _roomCreatePayload : null, RoomRosterFrames.PowerUserFlag925(this)));
	}

	private string BuildRoomCreateSignature(byte status)
	{
		if (status != 0)
		{
			return string.Empty;
		}
		try
		{
			return CharacterSelect925Writer.AccountFingerprintSignature(UserId, Fingerprint925);
		}
		catch (ArgumentException ex)
		{
			Log.Warn("room", "[{0}] firma v925 de sala no disponible: {1}", Slot, ex.Message);
			return string.Empty;
		}
	}

	private void ApplyPendingRoomCreation(RoomCreationOptions options)
	{
		PendingRoomName = options.Name;
		PendingRoomMap = options.MapId;
		PendingRoomMode = options.Mode;
		PendingRoomRounds = options.Rounds;
		PendingRoomDurationSec = options.DurationSeconds;
	}

	private void HandleRoomJoin(byte[] data)
	{
		PacketReader packetReader = new PacketReader(data);
		if (!packetReader.CanRead(2))
		{
			Disconnect(76);
			return;
		}
		ushort id = packetReader.UInt16();
		if (!packetReader.TryCString(8, out string value))
		{
			Disconnect(77);
			return;
		}
		Field field = _server.GetField(id);
		if (field == null)
		{
			SendEncryptedFrame(LobbyFrames.RoomJoinResult(1));
			return;
		}
		RoomJoinStatus roomJoinStatus = _server.TryJoinRoom(this, field, value);
		if (roomJoinStatus != 0)
		{
			SendEncryptedFrame(LobbyFrames.RoomJoinResult((byte)roomJoinStatus));
			return;
		}
		ApplyRoomConfiguration(field);
		SendRoomJoinDetail(field, value, field.Mode == 0);
		if (FieldObserver)
		{
			JoinMatchInProgressAsObserver(field);
		}
	}

	private void JoinMatchInProgressAsObserver(Field field)
	{
		lock (field.SyncRoot)
		{
			if (field.State != 2)
			{
				return;
			}
			PlayerRec playerRec = field.FindRec(this);
			if (playerRec == null || !playerRec.Observer)
			{
				return;
			}
			playerRec.State = 3;
			playerRec.Dead = false;
			PrepareRoomMatch();
		}
		SendEncryptedFrame(LobbyFrames.MatchStartAck());
		Log.Info("room", "[{0}] GM observador entra en la partida en curso de la sala {1}", Slot, field.Id);
	}

	private void HandleRoomQuickJoin()
	{
		if (IsLadder || !_server.TryQuickJoinField(this, out Field joinedField) || joinedField == null)
		{
			SendEncryptedFrame(LobbyFrames.QuickJoinEmpty());
			return;
		}
		ApplyRoomConfiguration(joinedField);
		SendRoomJoinDetail(joinedField, string.Empty, includeModeZeroAck: false);
	}

	private void HandleRoomReady(byte[] data)
	{
		if (data.Length < 1)
		{
			Disconnect(79);
			return;
		}
		Field field = _server.GetField(FieldId);
		if (field == null || Status != 2)
		{
			return;
		}
		byte b = ((data[0] != 0) ? ((byte)1) : ((byte)0));
		lock (field.SyncRoot)
		{
			PlayerRec playerRec = field.FindRec(this);
			if (playerRec == null)
			{
				return;
			}
			if (b == 0)
			{
				if (playerRec.State != 2)
				{
					return;
				}
				playerRec.State = 1;
			}
			else
			{
				if (playerRec.State != 1)
				{
					return;
				}
				playerRec.State = 2;
			}
			field.BroadcastField(61, new byte[2]
			{
				(byte)playerRec.Slot,
				b
			});
		}
		Log.Info("room", "[{0}] sala {1}: ready={2}", Slot, field.Id, b);
		if (b == 1 && field.IsLadder)
		{
			TryAutoStartLadder(field);
		}
	}

	private void HandleRoomChangeMaster()
	{
		Field field = _server.GetField(FieldId);
		if (field == null)
		{
			return;
		}
		byte oldSeat;
		byte newSeat;
		lock (field.SyncRoot)
		{
			if (!field.TryRotateMaster(this, out oldSeat, out newSeat))
			{
				return;
			}
			field.ResetLobbyReady();
			field.BroadcastField(60, RoomRosterFrames.MasterChanged925(newSeat, field.Master));
		}
		Log.Ok("room", "[{0}] sala {1}: host {2}->{3}", Slot, field.Id, oldSeat, newSeat);
	}

	private void HandleRoomChangeTeam()
	{
		Field field = _server.GetField(FieldId);
		if (field == null)
		{
			return;
		}
		byte oldSeat;
		byte newSeat;
		lock (field.SyncRoot)
		{
			if (!field.TryChangeTeam(this, out oldSeat, out newSeat))
			{
				SendMessage(62, new byte[1] { 2 });
				return;
			}
			field.BroadcastField(62, new byte[3] { 0, oldSeat, newSeat });
		}
		Log.Ok("room", "[{0}] sala {1}: time/seat {2}->{3}", Slot, field.Id, oldSeat, newSeat);
	}

	private void HandleRoomClose()
	{
		Field field = _server.GetField(FieldId);
		if (field != null && field.Master == this && _server.TryCloseField(this, out ClientSession[] members))
		{
			ClientSession[] array = members;
			for (int i = 0; i < array.Length; i++)
			{
				array[i].SendRoomListState();
			}
		}
	}

	private void HandleRoomKick(byte[] data)
	{
		if (data.Length < 1)
		{
			Disconnect(103);
			return;
		}
		byte b = data[0];
		Field field = _server.GetField(FieldId);
		if (field != null && _server.TryKickFieldMember(this, b, out ClientSession victim) && victim != null)
		{
			victim.SendRoomListState();
			Log.Ok("room", "[{0}] sala {1}: expulsou seat {2} sesión {3}", Slot, field.Id, b, victim.Slot);
		}
	}

	private void HandleRoomSlotStatus(byte[] data)
	{
		if (data.Length < 2)
		{
			Disconnect(115);
			return;
		}
		byte b = data[0];
		bool flag = data[1] != 0;
		Field field = _server.GetField(FieldId);
		if (field == null)
		{
			return;
		}
		lock (field.SyncRoot)
		{
			if (!field.TrySetSlotLock(this, b, !flag))
			{
				return;
			}
			field.BroadcastField(66, new byte[2]
			{
				b,
				data[1]
			});
		}
		Log.Info("room", "[{0}] sala {1}: slot {2} {3}", Slot, field.Id, b, flag ? "aberto" : "fechado");
	}

	internal void SendRoomListState()
	{
		InField = true;
		FieldSecondary = true;
		SecondActive = true;
		Status = 2;
		_server.SendChannelState(this, includeSelfPresence: true);
		SendCurrentRoomList();
	}

	internal void SendCurrentRoomList()
	{
		RoomListQuery query = _roomListQuery with
		{
			Cursor = 0,
			Forward = true
		};
		SendEncryptedFrame(LobbyFrames.GameList(_server.ListJoinableFields(this, query)));
	}

	private async Task HandleMatchStartAsync()
	{
		_ = 2;
		try
		{
			Field field = _server.GetField(FieldId);
			if (field == null || Status != 2)
			{
				SendEncryptedFrame(LobbyFrames.MatchStartAck(3));
			}
			else if (field.Mode != 0 || !_server.StageUsesTicket(field.MapId) || _server.EventTicketsUnlimited)
			{
				TryStartMatch(field, arm: true);
			}
			else
			{
				if (!TryStartMatch(field, arm: false))
				{
					return;
				}
				List<ClientSession> players = StartingPlayers(field);
				bool[] array = await _server.TakeStageTicketsAsync(players);
				if (array == null)
				{
					SendLobby(LobbyFrames.Notice("Todos los jugadores necesitan un ticket para entrar a este stage."));
					SendEncryptedFrame(LobbyFrames.MatchStartAck(3));
					return;
				}
				if (!TryStartMatch(field, arm: true))
				{
					await _server.GiveBackStageTicketsAsync(players, array);
				}
				foreach (ClientSession item in players)
				{
					await item.SendTicketBalanceAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Warn("room", "[{0}] inicio de partida: {1}", Slot, ex.Message);
		}
	}

	private static List<ClientSession> StartingPlayers(Field field)
	{
		lock (field.SyncRoot)
		{
			return (from record in field.Slots
				where record.Participant && record.Session != null
				select record.Session).ToList();
		}
	}

	private bool TryStartMatch(Field field, bool arm)
	{
		lock (field.SyncRoot)
		{
			if (field.Master != this)
			{
				SendEncryptedFrame(LobbyFrames.MatchStartAck(1));
				return false;
			}
			PlayerRec[] slots = field.Slots;
			foreach (PlayerRec playerRec in slots)
			{
				if (playerRec.Participant && playerRec.Session != this && !playerRec.LobbyReady)
				{
					SendEncryptedFrame(LobbyFrames.MatchStartAck(3));
					return false;
				}
			}
			List<ClientSession> list = StartingPlayers(field);
			if (!PvpStartRules.CanStart(field.Mode, list.Count, Authority))
			{
				SendEncryptedFrame(LobbyFrames.MatchStartAck(1));
				return false;
			}
			if (field.IsClanWar && field.Mode != 0 && !ClanWarRules.CanStart(field.TeamCount(0), field.TeamCount(1), field.TeamClan(0), field.TeamClan(1), Authority))
			{
				SendEncryptedFrame(LobbyFrames.MatchStartAck(4));
				return false;
			}
			string text = _server.StageStartDenial(field, list);
			if (text != null)
			{
				SendLobby(LobbyFrames.Notice(text));
				SendEncryptedFrame(LobbyFrames.MatchStartAck(3));
				return false;
			}
			if (!arm)
			{
				return true;
			}
			field.ArmMatch(Environment.TickCount64);
			field.MarkBotsLoaded();
			slots = field.Slots;
			foreach (PlayerRec playerRec2 in slots)
			{
				if (playerRec2.Occupied && playerRec2.Session != null)
				{
					playerRec2.Session.PrepareRoomMatch();
				}
			}
			field.BroadcastLobby(LobbyFrames.MatchStartAck());
		}
		Log.Ok("room", "[{0}] inició sala {1} con {2} jugador(es)", Slot, field.Id, field.Count);
		return true;
	}

	private void PrepareRoomMatch()
	{
		Interlocked.Exchange(ref _gameClockStarted, 0);
		Status = 3;
		ResetFieldPotionUsage();
	}

	private void ApplyRoomConfiguration(Field field)
	{
		PendingRoomName = field.Name;
		PendingRoomMap = field.MapId;
		PendingRoomMode = field.Mode;
		PendingRoomDurationSec = field.RoundDurationSec;
		PendingRoomRounds = field.MaxRounds;
	}

	private void SendClosedSeats925(Field field)
	{
		int num = 0;
		foreach (byte item in field.ClosedSeats())
		{
			SendMessage(66, new byte[2] { item, 0 });
			num++;
		}
		if (num > 0)
		{
			Log.Debug("room", "[{0}] sala {1}: {2} asiento(s) cerrado(s) enviados (límite {3})", Slot, field.Id, num, field.MaxPlayers);
		}
	}

	private void SendRoomJoinDetail(Field field, string echoedValue, bool includeModeZeroAck, bool pushed = false)
	{
		if (includeModeZeroAck)
		{
			using PacketWriter packetWriter = new PacketWriter();
			packetWriter.WriteUInt32((uint)GameInfoId).WriteWord(field.Id).WriteCString(echoedValue);
			SendMessage(38, packetWriter.ToArray());
		}
		lock (field.SyncRoot)
		{
			PlayerRec playerRec = field.FindRec(this);
			if (playerRec == null)
			{
				return;
			}
			if (!pushed)
			{
				RoomRosterFrames.BroadcastPlayerJoined(field, playerRec, this);
			}
			bool flag = pushed || field.Master != this;
			if (flag)
			{
				PublishRoomTunneling925(field, playerRec);
				SendMessage(161, RoomJoinFrame925.Build(field, playerRec));
			}
			byte[] array = RoomRosterFrames.Snapshot925Body(field);
			Log.Info("room", "[{0}] 0x37 sala {1}: {2}B cabecera={3}", Slot, field.Id, array.Length, Convert.ToHexString(array.AsSpan(0, Math.Min(24, array.Length))));
			SendMessage(55, array);
			SendClosedSeats925(field);
			if (flag)
			{
				SendRoomRoster925(field, playerRec);
			}
			if (!flag)
			{
				SendMessage(56, RoomRosterFrames.PlayerJoined925(field, playerRec, selfView: true));
			}
			_server?.RefreshKillRankingAsync(this);
			if (FieldInfoFrames.EchoOnJoin925)
			{
				byte[] array2 = FieldInfoFrames.Record925(field);
				Log.Info("room", "[{0}] 0x41 sala {1}: {2}B stage={3} opcoes={4}", Slot, field.Id, array2.Length, FieldInfoFrames.Stage925(field), Convert.ToHexString(FieldInfoFrames.Options925(field)));
				SendMessage(65, array2);
			}
		}
		Log.Ok("room", "[{0}] entrou na sala {1} seat={2}", Slot, field.Id, FieldSeat);
	}

	private void PublishRoomTunneling925(Field field, PlayerRec record)
	{
		switch (field.RegisterTunnelingPresence((byte)record.Slot, record.UsesTunneling))
		{
		case TunnelingPresenceChange.Enabled:
			field.BroadcastField(84, Array.Empty<byte>());
			break;
		case TunnelingPresenceChange.SyncEnabled:
			SendMessage(84, Array.Empty<byte>());
			break;
		}
	}

	private async Task HandleStoragePurchaseAsync(byte[] data)
	{
		if (!InventoryBuyRequest.TryParse925(data, out var request))
		{
			Disconnect(55);
			return;
		}
		if (!request.LimitedSale && !request.SpecialDiscount && LimitedSaleRules.Covers(_server.LimitedSale, request.ItemId, request.Currency, request.CouponFlag, DateTime.Now))
		{
			request = request with
			{
				LimitedSale = true
			};
		}
		if (!request.LimitedSale && (request.Currency > 1 || request.CouponFlag > 1))
		{
			SendStorageError(3);
			return;
		}
		ItemDef item = _server.FindItemDef(request.ItemId);
		if (item == null)
		{
			Log.Warn("shop", "[{0}] 0x2E objeto {1} sin definición en iteminfo", Slot, request.ItemId);
			SendStorageError(3);
			return;
		}
		byte b = _inventoryUiState.MutationStatus(InventoryMutationInProgress);
		if (b != 0)
		{
			SendStorageError(b);
			return;
		}
		if (!TryStartInventoryMutation())
		{
			SendStorageError(2);
			return;
		}
		ShopBuyInProgress = true;
		try
		{
			LimitedSaleClaim limited = null;
			int limitedPrice = 0;
			if (request.LimitedSale && !TryQuoteLimitedSale(request, out limited, out limitedPrice))
			{
				return;
			}
			int? specialPrice = null;
			if (request.SpecialDiscount && limited == null)
			{
				specialPrice = await ReserveSpecialDiscount925Async(request.ItemId, request.PaysGold);
				if (!specialPrice.HasValue)
				{
					SendStorageError(3);
					return;
				}
			}
			int? obj;
			if (!(limited != null))
			{
				int? num = specialPrice;
				if (!num.HasValue)
				{
					int? num2 = StorageEconomyRules.PurchasePrice(item, request.PaysGold);
					if (num2.HasValue)
					{
						int valueOrDefault = num2.GetValueOrDefault();
						obj = _server.SaleEventPrice(item, valueOrDefault);
					}
					else
					{
						obj = null;
					}
				}
				else
				{
					obj = num;
				}
			}
			else
			{
				obj = limitedPrice;
			}
			int? num3 = obj;
			if (!num3.HasValue)
			{
				Log.Warn("shop", "[{0}] 0x2E objeto {1} no comprable: moneda={2} shop={3} oro={4} cash={5}", Slot, request.ItemId, request.PaysGold ? "oro" : "cash", item.Shop, item.Gold, item.Cash);
				SendStorageError(3);
				return;
			}
			int num4 = ((request.LimitedSale || specialPrice.HasValue) ? 1 : PurchaseQuantityRules.Units(item, request.Quantity));
			int totalPrice;
			StoragePurchaseResult result;
			checked
			{
				totalPrice = num3.Value * num4;
				Log.Info("shop", "[{0}] 0x2E compra item={1} x{6} moneda={2} precio={3} cupón={4}/{5}", Slot, request.ItemId, request.PaysGold ? "oro" : "cash", totalPrice, request.CouponFlag, request.CouponSlot, num4);
				result = await _server.PurchaseStorageAsync(this, new StoragePurchaseIntent(request.ItemId, request.PaysGold, totalPrice, request.CouponFlag, request.CouponSlot, num4, limited));
				if (result.Status != 0)
				{
					if (specialPrice.HasValue)
					{
						await ReleaseSpecialDiscount925Async();
					}
					SendStorageError(result.Status);
					return;
				}
				if (specialPrice.HasValue)
				{
					await SendSpecialDiscount925Async();
				}
				if (limited != null)
				{
					_server.BroadcastLimitedSaleRecount(limited.ItemId, result.LimitedSaleRemaining);
				}
				SendStoragePurchaseAck(result);
				SendStorageSnapshot925();
				_server.RecordAchievements(this, AchievementRules.PurchaseCounters(item.Type, request.ItemId));
				if (request.UsesCoupon)
				{
					SendEncryptedFrame(Shop925Writer.StorageCellCleared((byte)request.CouponSlot));
				}
			}
			await OnPurchase925Async(request.PaysGold, Math.Max(0, totalPrice - result.CouponDiscount));
			SendStorageBalances();
		}
		finally
		{
			ShopBuyInProgress = false;
			FinishInventoryMutation();
		}
	}

	private async Task HandleStorageSaleAsync(byte[] data)
	{
		if (!InventorySellRequest.TryParse(data, out var request) || request.Slot >= 120)
		{
			Disconnect(59);
			return;
		}
		byte b = _inventoryUiState.MutationStatus(InventoryMutationInProgress);
		if (b != 0)
		{
			SendStorageSaleError(b);
			return;
		}
		if (!TryStartInventoryMutation())
		{
			SendStorageSaleError(2);
			return;
		}
		byte slot = request.Slot;
		try
		{
			if (slot >= BoxItems.Count || BoxItems[slot] == 0)
			{
				SendStorageSaleError(3);
				return;
			}
			int soldItem = BoxItems[slot];
			StorageSaleResult storageSaleResult = await _server.SellStorageAsync(this, slot);
			if (storageSaleResult.Status != 0)
			{
				SendStorageSaleError(3);
				return;
			}
			SendStorageSaleAck(slot, storageSaleResult);
			ItemDef itemDef = _server.FindItemDef(soldItem);
			if (itemDef != null)
			{
				_server.RecordAchievements(this, AchievementRules.SaleCounters(itemDef.Type));
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	private void SendStoragePurchaseAck(StoragePurchaseResult result)
	{
		ushort itemId = (ushort)((result.Grants.Length != 0) ? checked((ushort)result.Grants[0].ItemId) : 0);
		SendEncryptedFrame(Shop925Writer.PurchaseResult(0, itemId));
	}

	private void SendStorageBalances()
	{
		SendWallet925Async();
	}

	private async Task SendWallet925Async()
	{
		CashWallet cashWallet = await _server.Db.LoadCashWalletAsync(UserId);
		uint num = (uint)Math.Max(0, cashWallet.Cash);
		uint num2 = (uint)Math.Max(0, cashWallet.RCash);
		if (num + num2 != Cash)
		{
			Log.Warn("shop", "[{0}] cartera: sesión={1} BD cash={2}+rcash={3}; se usa la BD", Slot, Cash, num, num2);
		}
		Cash = num + num2;
		SendEncryptedFrame(CharacterSelect925Writer.BuildGold(Gold));
		SendEncryptedFrame(CharacterSelect925Writer.BuildBalances(Gold, num, num2));
		Log.Info("shop", "[{0}] cartera v925 enviada: 0xE3 oro={1} + 0xF4 oro={1} cash={2} rcash={3}", Slot, Gold, num, num2);
	}

	private void SendStorageError(byte status)
	{
		SendEncryptedFrame(Shop925Writer.PurchaseResult(status, 0));
	}

	private void SendStorageSaleError(byte status)
	{
		SendEncryptedFrame(Shop925Writer.SaleResult(status, 0u, 0));
	}

	private void SendStorageSaleAck(byte slot, StorageSaleResult result)
	{
		SendEncryptedFrame(Shop925Writer.SaleResult(0, checked((uint)Math.Max(0, result.Credit)), slot));
		SendStorageSnapshot925();
		SendStorageBalances();
	}

	private void SendStorageError(StorageMutationStatus status)
	{
		byte b;
		switch (status)
		{
		case StorageMutationStatus.NoSpace:
			b = 4;
			break;
		case StorageMutationStatus.LimitedSoldOut:
			b = 8;
			break;
		case StorageMutationStatus.InvalidCouponItem:
		case StorageMutationStatus.CouponNotForCurrency:
		case StorageMutationStatus.CouponDefinitionMissing:
			b = (byte)status;
			break;
		default:
			b = 3;
			break;
		}
		byte status2 = b;
		SendStorageError(status2);
	}

	internal void LoadRowSockets(IReadOnlyDictionary<int, ushort[]> sockets)
	{
		_socketsByRow.Clear();
		foreach (var (rowId, sockets2) in sockets)
		{
			SetRowSockets(rowId, sockets2);
		}
	}

	internal void SetRowSockets(int rowId, ushort[] sockets)
	{
		if (rowId > 0)
		{
			if (Array.Exists(sockets, (ushort socket) => socket != 0))
			{
				_socketsByRow[rowId] = sockets;
			}
			else
			{
				_socketsByRow.Remove(rowId);
			}
		}
	}

	internal ushort[]? RowSockets(int rowId)
	{
		if (!_socketsByRow.TryGetValue(rowId, out ushort[] value))
		{
			return null;
		}
		return (ushort[])value.Clone();
	}

	[IteratorStateMachine(typeof(_003CEquippedCombatRows_003Ed__839))]
	public IEnumerable<EquippedRow> EquippedCombatRows()
	{
		//yield-return decompiler failed: Unexpected instruction in Iterator.Dispose()
		return new _003CEquippedCombatRows_003Ed__839(-2)
		{
			_003C_003E4__this = this
		};
	}

	internal void BeginSocket925(byte[] data)
	{
		HandleSocket925Async(data);
	}

	private async Task HandleSocket925Async(byte[] data)
	{
		if (!SocketRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0xBB payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(SocketFrames.Result(2, default(SocketRequest), 0));
			return;
		}
		if (_inventoryUiState.MutationStatus(ShopBuyInProgress) != 0 || !TryStartInventoryMutation())
		{
			SendEncryptedFrame(SocketFrames.Result(2, request, 0));
			return;
		}
		try
		{
			await _storageMutationLock.WaitAsync();
			try
			{
				SocketOutcome socketOutcome = await _server.ApplySocketAsync(this, request);
				if (!socketOutcome.Consumed)
				{
					Log.Warn("shop", "[{0}] 0xBB rechazado: objeto {1} zócalo {2} herramienta {3}", Slot, request.TargetSlot, request.Index, request.ToolSlot);
				}
				SendEncryptedFrame(SocketFrames.Result(socketOutcome.Result, request, socketOutcome.Value));
				if (socketOutcome.Consumed)
				{
					SendStorageSnapshot925();
					SendEncryptedFrame(Shop925Writer.StorageCellCleared(request.ToolSlot));
				}
			}
			finally
			{
				_storageMutationLock.Release();
			}
		}
		finally
		{
			FinishInventoryMutation();
		}
	}

	internal void BeginStageBossKill925(StageBossKillReport report)
	{
		_server.OnStageBossKilled(this, report);
	}

	internal void BeginStageDropClaim925(StageDropClaimRequest request)
	{
		_server.ClaimStageDropAsync(this, request.Id);
	}

	private Task HandleEffectItemUseAsync(ItemUseRequest request)
	{
		return RunStorageMutationAsync(async delegate
		{
			byte cell = request.Slot;
			int itemId = request.ItemId;
			TimedEffectProduct product = TimedEffectRules.Product(itemId);
			if ((object)product != null)
			{
				ConsumeResult used = await _server.UseTimedEffectAsync(this, cell, itemId);
				if (!(await ConsumedAsync(used.Success, cell, itemId, 1)))
				{
					return;
				}
				SendEncryptedFrame(EffectFrames925.TimedEffect(product.Effect, used.Value));
			}
			else if (itemId == 10165)
			{
				ConsumeResult used = await _server.UseEnchant20Async(this, cell, itemId);
				if (!(await ConsumedAsync(used.Success, cell, itemId, 1)))
				{
					return;
				}
				OnEnchant20Used(used.Value);
			}
			else
			{
				int? num = EventTicketRules.Amount(itemId);
				if (num.HasValue)
				{
					int amount = num.GetValueOrDefault();
					ConsumeResult consumeResult = await _server.RedeemEventTicketAsync(this, cell, itemId);
					if (!(await ConsumedAsync(consumeResult.Success, cell, itemId, 1)))
					{
						return;
					}
					await SendTicketBalanceAsync();
					SendEncryptedFrame(EffectFrames925.TicketsAdded(request.ItemId, (ushort)amount));
				}
				else
				{
					if (EventPointBagRules.Max(itemId).HasValue)
					{
						await OpenEventPointBagAsync(cell, itemId);
						return;
					}
					byte b = await _server.UseExpBagAsync(this, cell, itemId);
					if (!(await ConsumedAsync(b == 0, cell, itemId, b)))
					{
						return;
					}
					CharSummary charSummary = await _server.ActiveCharacterSummaryAsync(this);
					if ((object)charSummary != null)
					{
						SendEncryptedFrame(EffectFrames925.CharacterProgress(charSummary));
					}
				}
			}
			SendItemUseResult(0);
		}, delegate
		{
			SendItemUseResult(1);
		});
	}

	internal async Task SendTicketBalanceAsync()
	{
		WorldDatabase.TicketBalance ticketBalance = await _server.Db.LoadTicketsAsync(GameInfoId, DailyTicketRules.Today());
		SendEncryptedFrame(EffectFrames925.EventTickets(ticketBalance.Free, ticketBalance.Event));
	}

	private async Task<bool> ConsumedAsync(bool success, byte cell, int itemId, byte failure = 1)
	{
		if (!success)
		{
			Log.Warn("shop", "[{0}] 0xD6 objeto {1} casilla {2} rechazado", Slot, itemId, cell);
			SendItemUseResult(failure);
			return false;
		}
		await ClearConsumedCellAsync(cell);
		return true;
	}

	private int ActiveWireLevel(byte cell, int itemId, int level)
	{
		return AutoEnchantRules.Apply(AutoEnchantActive, cell, (itemId == 0) ? null : _server.FindItemDef(itemId), level);
	}

	private int[] ActiveWireLevels()
	{
		int[] array = (int[])_potionLevel.Clone();
		if (!AutoEnchantActive)
		{
			return array;
		}
		byte b = 0;
		while (b <= 16 && b < array.Length)
		{
			array[b] = ActiveWireLevel(b, _potionSlot[b], array[b]);
			b++;
		}
		return array;
	}

	internal void SendCreatureCombo()
	{
		SendCreatureComboIcons();
		CreatureComboConfig creatureCombo = _server.CreatureCombo;
		SendEncryptedFrame(EffectFrames925.CreatureComboFlags(new ReadOnlySpan<int>(creatureCombo.Creatures.ToArray()), EquippedCreatures()));
		int creatureComboCount = _creatureComboCount;
		_creatureComboCount = CreatureComboRules.Count(creatureCombo, EquippedCreatures());
		if (CreatureComboRules.JustCompleted(creatureComboCount, _creatureComboCount))
		{
			string text = CreatureComboRules.CompleteNotice(creatureCombo);
			if (text != null)
			{
				SendEncryptedFrame(EffectFrames925.ServerPopup(text));
			}
		}
	}

	private void SendCreatureComboIcons()
	{
		CreatureComboConfig creatureCombo = _server.CreatureCombo;
		SendEncryptedFrame(EffectFrames925.CreatureCombo(new ReadOnlySpan<int>(creatureCombo.Creatures.ToArray()), creatureCombo.Tiers));
		_creatureComboCount = CreatureComboRules.Count(creatureCombo, EquippedCreatures());
	}

	internal async Task ClaimCreatureComboGiftAsync()
	{
		CreatureComboConfig creatureCombo = _server.CreatureCombo;
		CreatureComboGift gift = creatureCombo.Gift;
		if ((object)gift == null || GameInfoId <= 0 || !CreatureComboRules.Complete(creatureCombo, EquippedCreatures()))
		{
			return;
		}
		if (gift.Items.Any((int itemId) => _server.FindItemDef(itemId) == null))
		{
			Log.Warn("event", "[{0}] regalo del Creature Combo '{1}': hay objetos que no existen en el catálogo, no se entrega", Slot, gift.Id);
		}
		else if (await _server.Db.ClaimCreatureComboGiftAsync(GameInfoId, gift.Id, gift.Items))
		{
			Log.Ok("event", "[{0}] Creature Combo completo: regalo '{1}' al correo ({2} objeto(s))", Slot, gift.Id, gift.Items.Count);
			if (gift.Notice.Length != 0)
			{
				await Task.Delay(2500);
				SendEncryptedFrame(EffectFrames925.ServerPopup(gift.Notice));
			}
		}
	}

	internal EquipCharacter EquipProfile()
	{
		return new EquipCharacter(CharClass, CharLevel, Advance, Effects.IsActive(TimedEffect.NoLevelLimit, StageLevelFreePolicy.CurrentMinuteMarker(DateTime.Now)));
	}

	private async Task SendLobbyEffectsAsync()
	{
		if (!(await _server.Db.TakeTutorialQuestOfferAsync(GameInfoId)))
		{
			SendEncryptedFrame(EffectFrames925.TutorialQuestSeen());
		}
		if (!_server.EventNoticeActive)
		{
			SendEncryptedFrame(EffectFrames925.EventNoticeSeen());
		}
		SendCreatureComboIcons();
		await SendTicketBalanceAsync();
		LuckyKeys = await _server.Db.LoadLuckyKeysAsync(GameInfoId);
		SendLuckyKeys(0);
		SendEncryptedFrame(EventPointFrames925.Balance(await _server.Db.LoadEventPointsAsync(GameInfoId)));
		await SendLetterState925Async();
		await SendClanPointsAsync();
		await SendLoginRewardAsync();
		AnnounceLobbyAsync(DateTime.UtcNow);
	}

	private async Task SendClanPointsAsync()
	{
		if (ClanId > 0 && _server.Config.Clan.Enabled)
		{
			ClanLoginSnapshot clanLoginSnapshot = await _server.Db.LoadClanLoginSnapshotAsync(GameInfoId, ClanId);
			if (clanLoginSnapshot.Id > 0)
			{
				SendEncryptedFrame(ClanFrames.MemberPoints(clanLoginSnapshot.MemberPoint));
				SendEncryptedFrame(ClanFrames.ClanPoints(clanLoginSnapshot.Point));
			}
		}
	}

	private async Task AnnounceLobbyAsync(DateTime loginUtc)
	{
		_ = 1;
		try
		{
			DateTime? lastSent = null;
			bool wasInLobby = false;
			while (Authenticated && SlotActive)
			{
				LobbyAnnouncementsConfig lobbyAnnouncements = _server.LobbyAnnouncements;
				DateTime utcNow = DateTime.UtcNow;
				if ((object)lobbyAnnouncements != null && lobbyAnnouncements.Enabled && !LobbyAnnouncementRules.InWindow(lobbyAnnouncements, loginUtc, utcNow))
				{
					break;
				}
				if ((object)lobbyAnnouncements == null || !lobbyAnnouncements.Enabled)
				{
					wasInLobby = false;
					await Task.Delay(2000);
					continue;
				}
				bool flag = ChannelSlot != byte.MaxValue && _server.GetField(FieldId)?.FindRec(this) == null;
				if (flag && (!wasInLobby || LobbyAnnouncementRules.Due(lobbyAnnouncements, lastSent, utcNow)))
				{
					foreach (string item in LobbyAnnouncementRules.Lines(lobbyAnnouncements))
					{
						SendLobby(LobbyFrames.Notice(item));
					}
					lastSent = utcNow;
					if (lobbyAnnouncements.RepeatSeconds == 0)
					{
						break;
					}
				}
				wasInLobby = flag;
				await Task.Delay(2000);
			}
		}
		catch (Exception ex)
		{
			Log.Warn("event", "[{0}] anuncios del lobby: {1}", Slot, ex.Message);
		}
	}

	private async Task SendEntryConfirmationAsync()
	{
		int delay = EntryAckDelayMs;
		try
		{
			if (delay > 0)
			{
				await Task.Delay(delay);
			}
			if (Connected)
			{
				SendMessage(354, new byte[1]);
				Log.Ok("login", "[{0}] confirmación de ingreso v925 enviada (retardo {1} ms)", Slot, delay);
			}
		}
		catch (Exception ex)
		{
			Log.Warn("login", "[{0}] no se pudo confirmar el ingreso v925: {1}", Slot, ex.Message);
		}
	}

	private async Task CloseAfterVoluntaryExitAsync()
	{
		try
		{
			await Task.Delay(250);
		}
		catch
		{
		}
		await CloseAsync();
	}

	private bool TryHandle925Connection(ushort opcode, byte[] data)
	{
		switch (opcode)
		{
		case 65534:
			if (!Authenticated || !SlotActive || data.Length != 8 || !Array.TrueForAll(data, (byte value) => value == 0))
			{
				Disconnect(2);
				return true;
			}
			Log.Info("client", "[{0}] salida voluntaria hacia selección de servidor", Slot);
			SendMessage(65534, new byte[8]);
			CloseAfterVoluntaryExitAsync();
			return true;
		case 336:
		{
			if (EquipmentBridge925.TryRequest(data, out var characterId))
			{
				byte b = data[5];
				if (!((b == 2) ? EquipmentBridge925.CanPrefetch(Authenticated, SlotActive, ActiveCharId, characterId, Status) : EquipmentBridge925.CanServe(Authenticated, SlotActive, ActiveCharId, characterId, Status, _inventoryUiState.IsOpen)))
				{
					Log.Warn("shop", "[{0}] snapshot R925 descartado: activo={1}, solicitado={2}, estado={3}, inventario={4}, autenticado={5}, slot={6}", Slot, ActiveCharId, characterId, Status, _inventoryUiState.IsOpen, Authenticated, SlotActive);
					return true;
				}
				if (b == 1)
				{
					SendMessage(336, new byte[1]);
				}
				_equipmentBridge925Enabled = true;
				SendEncryptedFrame(EquipmentBridge925.Build(ActiveCharId, _potionSlot, ActiveWireLevels(), ActiveWireCounts(), b, ActiveAppearances(), ActiveDetails()));
				Log.Info("shop", "[{0}] snapshot R925 v1 enviado: personaje={1}, 23 casillas, operación={2}", Slot, ActiveCharId, b);
				return true;
			}
			if (!AcceptsInventoryInterfaceNotice(data))
			{
				Disconnect(2);
				return true;
			}
			ClearGachaRound();
			SendMessage(336, new byte[1]);
			Log.Debug("shop", "[{0}] selección temporal de inventario restablecida", Slot);
			ScheduleActiveZoneRepaint();
			return true;
		}
		case 210:
			if (!AcceptsInventoryInterfaceNotice(data))
			{
				Disconnect(2);
				return true;
			}
			Log.Debug("shop", "[{0}] aviso de interfaz de inventario v925 recibido; sin cambios de objetos", Slot);
			ScheduleActiveZoneRepaint();
			return true;
		case 303:
		{
			if (!Authenticated || !SlotActive || ActiveCharId <= 0 || Status != 2 || data.Length != 8 || data[0] != 3 || data[1] != byte.MaxValue || data[2] != 0)
			{
				Disconnect(2);
				return true;
			}
			for (int k = 3; k < data.Length; k++)
			{
				if (data[k] != 0)
				{
					Disconnect(2);
					return true;
				}
			}
			_tutorialState925 = data.AsSpan(0, 3).ToArray();
			byte[] array = new byte[4];
			_tutorialState925.CopyTo(array, 1);
			SendMessage(303, array);
			Log.Ok("login", "[{0}] estado inicial de tutorial v925 confirmado", Slot);
			return true;
		}
		default:
		{
			int status;
			uint length;
			if (Authenticated && SlotActive && opcode == 154)
			{
				switch (ClientReport925.Classify(data, out status, out length))
				{
				case ClientReport925.Kind.Invalid:
					Disconnect(2);
					return true;
				case ClientReport925.Kind.Status:
					Log.Info("login", "[{0}] informe v925 con código de estado {1}; se ignora", Slot, status);
					return true;
				default:
					Log.Debug("login", "[{0}] informe v925 recibido: tipo={1}, longitud={2}; validación externa no implementada", Slot, data[0], length);
					return true;
				}
			}
			if (Authenticated && SlotActive && opcode == 132)
			{
				if (data.Length != 8 || !Array.TrueForAll(data, (byte value) => value == 0))
				{
					Disconnect(2);
					return true;
				}
				SendMailCount925Async();
				Log.Debug("login", "[{0}] solicitud inicial v925 0x{1:X2} atendida", Slot, opcode);
				return true;
			}
			if (Authenticated && SlotActive && opcode == 14)
			{
				if (data.Length != 8 || UdpEndpoint == null)
				{
					Disconnect(2);
					return true;
				}
				for (int i = 2; i < data.Length; i++)
				{
					if (data[i] != 0)
					{
						Disconnect(2);
						return true;
					}
				}
				using PacketWriter packetWriter = new PacketWriter();
				packetWriter.WriteByte(0);
				NetworkEndpointCodec.Write(packetWriter, UdpEndpoint);
				NetworkEndpointCodec.Write(packetWriter, UdpAdvertisedEndpoint ?? UdpEndpoint);
				SendMessage(14, packetWriter.ToArray());
				Log.Ok("login", "[{0}] confirmación UDP v925 enviada", Slot);
				return true;
			}
			if (opcode != 354)
			{
				return false;
			}
			if (!Authenticated || !SlotActive || data.Length != 20 || !NetworkEndpointCodec.TryRead(data.AsSpan(0, 6), out IPEndPoint endpoint) || !NetworkEndpointCodec.TryRead(data.AsSpan(6, 6), out IPEndPoint endpoint2) || endpoint.Port == 0 || endpoint2.Port == 0 || !IPAddress.TryParse(RemoteIp, out IPAddress address) || !UdpPeerAddress925.SameHost(address, endpoint.Address))
			{
				Log.Warn("udp", "[{0}] confirmación de conexión v925 no válida: TCP {1}, endpoints {2}", Slot, RemoteIp, Convert.ToHexString(data, 0, Math.Min(12, data.Length)));
				Disconnect(2);
				return true;
			}
			endpoint2 = UdpPeerAddress925.Advertised(address, endpoint, endpoint2);
			for (int j = 12; j < data.Length; j++)
			{
				if (data[j] != 0)
				{
					Disconnect(2);
					return true;
				}
			}
			NotifyUdpReady(endpoint, endpoint2, 1);
			SendEntryConfirmationAsync();
			Log.Ok("login", "[{0}] endpoints v925 registrados; confirmación de ingreso programada", Slot);
			return true;
		}
		}
	}

	private bool AcceptsInventoryInterfaceNotice(byte[] data)
	{
		if (!Authenticated || !SlotActive)
		{
			return false;
		}
		if (data.Length != 8 || !Array.TrueForAll(data, (byte value) => value == 0))
		{
			return false;
		}
		bool num = ActiveCharId > 0 && Status == 2;
		bool flag = CharSelectInventoryPrimePolicy.AcceptsInterfaceNotice(_charSelectInventoryPrimed, ActiveCharId, InField, Status);
		return num || flag;
	}

	private void ScheduleActiveZoneRepaint()
	{
		if (_activeZonePaintPending)
		{
			if (_inventoryUiState.IsOpen || !CharSelectPreviewPaintAllowed)
			{
			}
			_activeZonePaintPending = false;
			int activeZonePaintDelayMs = ActiveZonePaintDelayMs;
			if (activeZonePaintDelayMs <= 0)
			{
				RepaintActiveZone925();
				return;
			}
			Log.Info("shop", "[{0}] zona activa v925: repintado programado en {1} ms", Slot, activeZonePaintDelayMs);
			RepaintActiveZoneAfterDelayAsync(activeZonePaintDelayMs);
		}
	}

	private async Task RepaintActiveZoneAfterDelayAsync(int delay)
	{
		try
		{
			await Task.Delay(delay);
			if (Connected && (_inventoryUiState.IsOpen || CharSelectPreviewPaintAllowed))
			{
				RepaintActiveZone925();
			}
		}
		catch (Exception ex)
		{
			Log.Warn("shop", "[{0}] no se pudo repintar la zona activa v925: {1}", Slot, ex.Message);
		}
	}

	internal void BeginStatBuffUse925(byte[] data)
	{
		HandleStatBuffUseAsync(data);
	}

	internal void BeginPuStatUse925(byte[] data)
	{
		HandlePuStatUseAsync(data);
	}

	internal void BeginPostMarkRemove925(byte[] data)
	{
		HandlePostMarkRemoveAsync(data);
	}

	internal void BeginDye925(byte[] data)
	{
		HandleDyeAsync(data);
	}

	private async Task HandleStatBuffUseAsync(byte[] data)
	{
		if (!CharacterCellRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0x96 payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(WindowUse925Frames.StatBuff(2, 0u, 0, 0u, 0));
			return;
		}
		await RunStorageMutationAsync(async delegate
		{
			var (statBuffOutcome, state2) = await _server.UseStatBuffAsync(this, request);
			if (statBuffOutcome != 0)
			{
				Log.Warn("shop", "[{0}] 0x96 Stat Buff casilla {1}: {2}", Slot, request.Cell, statBuffOutcome);
				Reply((byte)((statBuffOutcome == StatBuffOutcome.AlreadyActive) ? 1 : 2));
			}
			else
			{
				await ClearConsumedCellAsync(request.Cell);
				Reply(0, state2);
			}
		}, delegate
		{
			Reply(2);
		});
		void Reply(byte result, StatBuffState state = default(StatBuffState))
		{
			SendEncryptedFrame(WindowUse925Frames.StatBuff(result, request.CharacterId, state.Stats, state.Expiry, request.Cell));
		}
	}

	private async Task HandlePuStatUseAsync(byte[] data)
	{
		if (!CharacterCellRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0xBC payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(WindowUse925Frames.PuStat(1, 0, 0u, PowerLevelPoint));
			return;
		}
		await RunStorageMutationAsync(async delegate
		{
			var (result, points) = await _server.UsePuStatAsync(this, request.Cell);
			if (!result.Success)
			{
				Log.Warn("shop", "[{0}] 0xBC PU Stat casilla {1} rechazado", Slot, request.Cell);
				Rejected();
			}
			else
			{
				await ClearConsumedCellAsync(request.Cell);
				SendEncryptedFrame(WindowUse925Frames.PuStat(0, request.Cell, (uint)points, result.Value));
			}
		}, Rejected);
		void Rejected()
		{
			SendEncryptedFrame(WindowUse925Frames.PuStat(1, request.Cell, 0u, PowerLevelPoint));
		}
	}

	private async Task HandlePostMarkRemoveAsync(byte[] data)
	{
		if (!PostMarkRemoveRequest.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0x149 payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(WindowUse925Frames.PostMarkRemoved(1));
			return;
		}
		await RunStorageMutationAsync(async delegate
		{
			PostMarkOutcome postMarkOutcome = await _server.RemovePostMarkAsync(this, request);
			if (postMarkOutcome != 0)
			{
				Log.Warn("shop", "[{0}] 0x149 casillas {1}->{2}: {3}", Slot, request.RemoverCell, request.TargetCell, postMarkOutcome);
				SendEncryptedFrame(WindowUse925Frames.PostMarkRemoved((byte)((postMarkOutcome != PostMarkOutcome.NotPosted) ? 1 : 3)));
			}
			else
			{
				await ClearConsumedCellAsync(request.RemoverCell);
				SendEncryptedFrame(WindowUse925Frames.PostMarkRemoved(0));
				SendStorageSnapshot925();
			}
		}, delegate
		{
			SendEncryptedFrame(WindowUse925Frames.PostMarkRemoved(1));
		});
	}

	private async Task HandleDyeAsync(byte[] data)
	{
		if (!Dye925Request.TryParse(data, out var request))
		{
			Log.Warn("shop", "[{0}] 0x12C payload inválido ({1} B)", Slot, data.Length);
			SendEncryptedFrame(WindowUse925Frames.Dyed(1, (byte)((data.Length != 0) ? data[0] : 0), 0u));
			return;
		}
		await RunStorageMutationAsync(async delegate
		{
			uint? color = await _server.DyeAsync(this, request);
			if (!color.HasValue)
			{
				Log.Warn("shop", "[{0}] 0x12C tinte {1} (casilla {2}) sobre la casilla activa {3} ({4}) rechazado", Slot, request.DyeId, request.DyeCell, request.GarmentCell, request.GarmentId);
				Rejected();
			}
			else
			{
				await ClearConsumedCellAsync(request.DyeCell);
				SendEncryptedFrame(WindowUse925Frames.Dyed(0, request.GarmentCell, color.Value));
				_server.RecordAchievement(this, AchievementCounterKey.Of(48), 1L);
			}
		}, Rejected);
		void Rejected()
		{
			SendEncryptedFrame(WindowUse925Frames.Dyed(1, request.GarmentCell, 0u));
		}
	}

	private async Task ClearConsumedCellAsync(byte cell)
	{
		SetBoxItems(await _server.Db.LoadStorageItemsAsync(GameInfoId));
		SendEncryptedFrame(Shop925Writer.StorageCellCleared(cell));
	}
}
