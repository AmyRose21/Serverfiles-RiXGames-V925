using System;
using System.Collections;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Sockets;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using RakionServer.Common;
using RakionServer.World.BotEngine;
using RakionServer.World.CharSelect;
using RakionServer.World.Database;
using RakionServer.World.Domain;
using RakionServer.World.Infrastructure;
using RakionServer.World.Network;

namespace RakionServer.World;

public sealed class WorldServer
{
	private sealed class Bot925Track
	{
		public (Guid Match, byte Round) RoundKey;

		public BotVector? Anchor;

		public long LastMoveMs;

		public long WaitingSince;

		public bool Provoked;

		public long ProtectionEndsAtMs;

		public long LastHeartbeatMs;

		public byte LastReactionAttack;

		public bool LastReactionKnockdown;
	}

	private readonly record struct BotCombatOutcome(byte AttackerSeat, byte BotSeat, int Damage, int RemainingHealth, byte[] VitalsEvent, byte[] ReactionPacket, byte[]? DeathEvent, byte[]? DeathBody, bool Died, byte[]? AttackerVitals);

	private readonly record struct BotHumanCombatOutcome(byte BotSeat, byte VictimSeat, PlayerDamageResult Damage, byte[] Animation, byte[] DamageEvent, byte[] VitalsEvent, byte[]? DeathEvent, byte[]? DeathBody);

	private readonly record struct HumanRespawnOutcome(byte VictimSeat, byte[] RespawnEvent, byte[] VitalsEvent);

	private sealed record ClanWarCapture(byte Winner, int ClanA, string NameA, int[] UsersA, int ClanB, string NameB, int[] UsersB);

	private sealed record MatchSettlementSnapshot(Guid MatchId, int FieldId, IReadOnlyList<MatchSettlementPlayer> Players, ClanWarCapture? ClanWar = null, LadderCapture? Ladder = null);

	private sealed record MatchSettlementPlayer(ClientSession Session, int CharacterId, int Seat, uint ResultPoints, int Win, int Lose, int Draw);

	private readonly record struct InventoryHydration(int ActiveItems, int VisibleStorageItems, int HiddenStorageItems);

	private sealed record LadderPlayer(ClientSession Session, int CharacterId, byte Seat, LadderOutcome Outcome);

	private sealed record LadderCapture(byte Winner, IReadOnlyList<LadderPlayer> Players);

	[CompilerGenerated]
	private sealed class _003CBuildNativePackets_003Ed__54 : IEnumerable<byte[]>, IEnumerable, IEnumerator<byte[]>, IEnumerator, IDisposable
	{
		private int _003C_003E1__state;

		private byte[] _003C_003E2__current;

		private int _003C_003El__initialThreadId;

		private BotPlayer bot;

		public BotPlayer _003C_003E3__bot;

		private PlayerRec record;

		public PlayerRec _003C_003E3__record;

		private int fieldId;

		public int _003C_003E3__fieldId;

		private long nowMs;

		public long _003C_003E3__nowMs;

		private bool _003Cmoving_003E5__2;

		byte[] IEnumerator<byte[]>.Current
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
		public _003CBuildNativePackets_003Ed__54(int _003C_003E1__state)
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
			switch (_003C_003E1__state)
			{
			default:
				return false;
			case 0:
				_003C_003E1__state = -1;
				if (!bot.Alive || bot.HitReactionUntilMs != 0L)
				{
					return false;
				}
				_003Cmoving_003E5__2 = (bot.EngineControls & (BotControls.W | BotControls.A | BotControls.S | BotControls.D)) != 0;
				_003C_003E2__current = BotMovement.SynthesizeMove((byte)record.Slot, bot.Position, bot.Heading, ++bot.MoveSeq, PlayerActionState.Normal, 150);
				_003C_003E1__state = 1;
				return true;
			case 1:
				_003C_003E1__state = -1;
				_003C_003E2__current = BotMovement.SynthesizeKeystate((byte)record.Slot, ++bot.MoveSeq, _003Cmoving_003E5__2);
				_003C_003E1__state = 2;
				return true;
			case 2:
				_003C_003E1__state = -1;
				if (bot.ShouldPublishControls(bot.EngineControls))
				{
					PlayerNormalAnimation playerNormalAnimation = BotMovement.AnimationForControls(bot.EngineControls);
					Log.Info("bot-entity", "field={0} bot={1} wireAnimation=Normal/{2} controls={3}", fieldId, record.Slot, playerNormalAnimation, bot.EngineControls);
					_003C_003E2__current = BotMovement.SynthesizeNormalAnimation((byte)record.Slot, ++bot.MoveSeq, playerNormalAnimation);
					_003C_003E1__state = 3;
					return true;
				}
				goto IL_01b5;
			case 3:
				_003C_003E1__state = -1;
				goto IL_01b5;
			case 4:
				{
					_003C_003E1__state = -1;
					break;
				}
				IL_01b5:
				bot.ObserveEngineAttack(nowMs);
				break;
			}
			if (bot.TryTakeAttackAnimation(nowMs, out var animationId))
			{
				Log.Info("bot-entity", "field={0} bot={1} wireAnimation=Attack/{2}", fieldId, record.Slot, animationId);
				_003C_003E2__current = BotMovement.SynthesizeAttack((byte)record.Slot, ++bot.MoveSeq, animationId);
				_003C_003E1__state = 4;
				return true;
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
		IEnumerator<byte[]> IEnumerable<byte[]>.GetEnumerator()
		{
			_003CBuildNativePackets_003Ed__54 _003CBuildNativePackets_003Ed__;
			if (_003C_003E1__state == -2 && _003C_003El__initialThreadId == Environment.CurrentManagedThreadId)
			{
				_003C_003E1__state = 0;
				_003CBuildNativePackets_003Ed__ = this;
			}
			else
			{
				_003CBuildNativePackets_003Ed__ = new _003CBuildNativePackets_003Ed__54(0);
			}
			_003CBuildNativePackets_003Ed__.fieldId = _003C_003E3__fieldId;
			_003CBuildNativePackets_003Ed__.record = _003C_003E3__record;
			_003CBuildNativePackets_003Ed__.bot = _003C_003E3__bot;
			_003CBuildNativePackets_003Ed__.nowMs = _003C_003E3__nowMs;
			return _003CBuildNativePackets_003Ed__;
		}

		[DebuggerHidden]
		IEnumerator IEnumerable.GetEnumerator()
		{
			return ((IEnumerable<byte[]>)this).GetEnumerator();
		}
	}

	private AchievementCatalog? _achievementCatalog;

	private const int Bot925MoveIntervalMs = 100;

	private const int Bot925SpawnProtectionMs = 6000;

	private const int Bot925HeartbeatMs = 50000;

	private const ushort Bot925MaxDelta = 65534;

	private static readonly byte[] Bot925AttackIds = new byte[3] { 0, 1, 8 };

	private readonly ConditionalWeakTable<BotPlayer, Bot925Track> _bot925Tracks = new ConditionalWeakTable<BotPlayer, Bot925Track>();

	private readonly Lazy<Bot925UdpSender> _bot925Udp;

	private const byte ServerConfirmedCombatCause = 8;

	private readonly object _chaosDungeonLock = new object();

	private ChaosDungeonFile? _chaosDungeonFile;

	private static readonly TimeSpan UnauthorizedNoticeMute = TimeSpan.FromMinutes(1L);

	private readonly object _christmasEventLock = new object();

	private ChristmasEventFile? _christmasEventFile;

	private RoundCreatureEventFile? _roundCreatureEventFile;

	private const byte ActivityApproved = 1;

	private const byte ActivityRejected = 2;

	private const byte ActivityExpelled = 3;

	private const byte ActivityLeft = 7;

	private readonly object _creatureComboLock = new object();

	private CreatureComboFile? _creatureComboFile;

	private readonly WorldConfig _cfg;

	private readonly WorldDatabase _db;

	private readonly ChatModerationEngine _chatModeration;

	private readonly ICharacterDeleteNotifier _characterDeleteNotifier;

	private readonly BotEngineCoordinator _botEngine;

	private BrokerLink? _broker;

	private Socket? _listener;

	private UdpGameplay? _udpGame;

	private CancellationTokenSource? _cts;

	private readonly ConcurrentDictionary<ushort, ClientSession> _sessions = new ConcurrentDictionary<ushort, ClientSession>();

	private readonly ConcurrentDictionary<Guid, byte> _settlementsInFlight = new ConcurrentDictionary<Guid, byte>();

	private readonly ConcurrentDictionary<Guid, byte> _settlementsApplied = new ConcurrentDictionary<Guid, byte>();

	private readonly ConcurrentDictionary<int, SemaphoreSlim> _characterLocks = new ConcurrentDictionary<int, SemaphoreSlim>();

	private readonly SemaphoreSlim _characterNameLock = new SemaphoreSlim(1, 1);

	private readonly SemaphoreSlim _buddyIdentityLock = new SemaphoreSlim(1, 1);

	private int _currentUsers;

	private int _nextSlotHint;

	public readonly List<WorldGroup> Groups = new List<WorldGroup>
	{
		new WorldGroup(1, Special: false)
	};

	public readonly List<Channel> Channels = new List<Channel>
	{
		new Channel(0, new ChannelOptions
		{
			Name = "channel01"
		})
	};

	public readonly uint[] GmVars = new uint[512];

	public int EchoReference;

	public int EchoMatchCount;

	public readonly List<Field> Fields = new List<Field>();

	public readonly List<Room> Rooms = new List<Room>
	{
		new Room(0)
	};

	private readonly object _fieldCreationLock = new object();

	private readonly ConcurrentDictionary<int, long> _fieldStatusBeat = new ConcurrentDictionary<int, long>();

	private Dictionary<(byte Cls, byte Level), int> _levelCurve = new Dictionary<(byte, byte), int>();

	private Dictionary<(byte Cls, byte Level), int>? _clientLevelCurve;

	private Dictionary<int, ItemDef> _itemDefs = new Dictionary<int, ItemDef>();

	private const int EnchantHighLevelFrom = 15;

	private const int EnchantMaxLevel = 20;

	private EventSwitchFile<PlayRewardConfig>? _playRewardFile;

	private EventSwitchFile<AttendanceConfig>? _attendanceFile;

	private EventSwitchFile<SpecialDiscountConfig>? _specialDiscountFile;

	private EventSwitchFile<SaleEventConfig>? _saleEventFile;

	private EventSwitchFile<GoldLotteryConfig>? _goldLotteryFile;

	private EventSwitchFile<CashReturnConfig>? _cashReturnFile;

	private EventSwitchFile<CashSpendConfig>? _cashSpendFile;

	private EventSwitchFile<NthPurchaseConfig>? _nthPurchaseFile;

	private EventSwitchFile<Enchant20Config>? _enchant20File;

	private EventSwitchFile<PremiumPackConfig>? _premiumPackFile;

	private readonly SemaphoreSlim _cashReturnSettleGate = new SemaphoreSlim(1, 1);

	private string _cashReturnSettled = "";

	private readonly object _eventNoticeLock = new object();

	private EventNoticeFile? _eventNoticeFile;

	private EventRulesCatalog? _eventRulesCatalog;

	private readonly object _scheduleLock = new object();

	private EventScheduleFile? _scheduleFile;

	private readonly Dictionary<string, LetterEventFile> _letterPresets = new Dictionary<string, LetterEventFile>();

	private readonly Dictionary<string, ChristmasEventFile> _christmasPresets = new Dictionary<string, ChristmasEventFile>();

	private string _scheduleSignature = "";

	private readonly object _eventSwitchLock = new object();

	private EventSwitchFile<EventSwitch>? _superModeFile;

	private EventSwitchFile<EventSwitch>? _killCountFile;

	private EventSwitchFile<EventSwitch>? _eventTicketFile;

	private EventSwitchFile<HotTimeConfig>? _hotTimeFile;

	private EventSwitchFile<OnePlusOneConfig>? _onePlusOneFile;

	private EventSwitchFile<ReferrerConfig>? _referrerFile;

	private EventPercentagesFile? _eventPercentagesFile;

	private IReadOnlyList<GachaItem> _gachaCatalog = Array.Empty<GachaItem>();

	private Dictionary<(int Npc, byte Level), long> _cellLevelCurve = new Dictionary<(int, byte), long>();

	private long _cellLevel99Cap;

	private Dictionary<int, List<int>>? _autoPermanentItems;

	private readonly LadderQueue<ClientSession> _ladderQueue = new LadderQueue<ClientSession>();

	private Socket? _ladderListener;

	private readonly object _letterEventLock = new object();

	private LetterEventFile? _letterEventFile;

	private LimitedSaleScheduleFile? _limitedSaleFile;

	private bool _limitedSaleOpen;

	private readonly object _lobbyAnnouncementsLock = new object();

	private LobbyAnnouncementsFile? _lobbyAnnouncementsFile;

	private QuestCatalog? _questCatalog;

	private IReadOnlyList<DecomposeReward> _decomposeTable = Array.Empty<DecomposeReward>();

	private IReadOnlyList<DevelopRecipe> _developRecipes = Array.Empty<DevelopRecipe>();

	private int _stageDropSequence;

	private StageCatalog _stageCatalog = new StageCatalog(Array.Empty<StageDefinition>());

	public const int PostMarkRemoverId = 10161;

	private bool Bot925TestMode => _cfg.BotEngine.Pruebas925;

	public ChaosDungeonConfig? ChaosDungeon
	{
		get
		{
			lock (_chaosDungeonLock)
			{
				if (_chaosDungeonFile == null)
				{
					_chaosDungeonFile = new ChaosDungeonFile(Path.Combine(ConfigDirectory(), "chaos-dungeon.json"));
				}
				_chaosDungeonFile.Reload();
				return _chaosDungeonFile.Current;
			}
		}
	}

	public ChristmasEventConfig? ChristmasEvent
	{
		get
		{
			ChristmasEventConfig current;
			lock (_christmasEventLock)
			{
				if (_christmasEventFile == null)
				{
					_christmasEventFile = new ChristmasEventFile(Path.Combine(ConfigDirectory(), "evento-navidad.json"));
				}
				_christmasEventFile.Reload();
				current = _christmasEventFile.Current;
			}
			ChristmasEventConfig christmasEventConfig = ApplySchedule(current);
			if (christmasEventConfig != null)
			{
				int? christmasChance = EventPercentages.ChristmasChance;
				if (christmasChance.HasValue)
				{
					int valueOrDefault = christmasChance.GetValueOrDefault();
					return christmasEventConfig with
					{
						SpawnChance = valueOrDefault
					};
				}
			}
			return christmasEventConfig;
		}
	}

	public RoundCreatureEventConfig? RoundCreatureEvent
	{
		get
		{
			lock (_christmasEventLock)
			{
				if (_roundCreatureEventFile == null)
				{
					_roundCreatureEventFile = new RoundCreatureEventFile(Path.Combine(ConfigDirectory(), "evento-criatura-ronda.json"));
				}
				_roundCreatureEventFile.Reload();
				RoundCreatureEventConfig current = _roundCreatureEventFile.Current;
				object result;
				if (current != null)
				{
					int? roundCreatureChance = EventPercentages.RoundCreatureChance;
					if (roundCreatureChance.HasValue)
					{
						int valueOrDefault = roundCreatureChance.GetValueOrDefault();
						result = current with
						{
							SpawnChance = valueOrDefault
						};
						goto IL_0084;
					}
				}
				result = current;
				goto IL_0084;
				IL_0084:
				return (RoundCreatureEventConfig?)result;
			}
		}
	}

	private byte ClanWarWorldIndex => (byte)Math.Clamp(_cfg.ServerId - 1, 0, 255);

	public CreatureComboConfig CreatureCombo
	{
		get
		{
			lock (_creatureComboLock)
			{
				if (_creatureComboFile == null)
				{
					_creatureComboFile = new CreatureComboFile(Path.Combine(ConfigDirectory(), "creature-combo.json"));
				}
				_creatureComboFile.Reload();
				return _creatureComboFile.Current;
			}
		}
	}

	public BotManager Bots { get; } = new BotManager();


	public bool Locked { get; private set; }

	public PuConfig PuConfig { get; private set; } = new PuConfig();


	public EnchantConfig EnchantConfig { get; private set; } = new EnchantConfig();


	public int MaxUser => _cfg.MaxUser;

	public int CurrentUsers => Volatile.Read(ref _currentUsers);

	public IEnumerable<ClientSession> Sessions => _sessions.Values;

	public WorldConfig Config => _cfg;

	public WorldDatabase Db => _db;

	public PlayRewardConfig PlayReward => EventSwitchConfig(ref _playRewardFile, EventBlock2Files.PlayReward, PlayRewardConfig.Off);

	public AttendanceConfig Attendance => EventSwitchConfig(ref _attendanceFile, EventBlock2Files.Attendance, AttendanceConfig.Off);

	public SpecialDiscountConfig SpecialDiscount => EventSwitchConfig(ref _specialDiscountFile, EventBlock2Files.SpecialDiscount, SpecialDiscountConfig.Off);

	public SaleEventConfig SaleEvent
	{
		get
		{
			SaleEventConfig saleEventConfig = EventSwitchConfig(ref _saleEventFile, EventBlock2Files.SaleEvent, SaleEventConfig.Off);
			EventPercentages eventPercentages = EventPercentages;
			SaleEventConfig saleEventConfig2 = saleEventConfig._003CClone_003E_0024();
			int? discountPercent = eventPercentages.DiscountPercent;
			int percent;
			if (discountPercent.HasValue)
			{
				int valueOrDefault = discountPercent.GetValueOrDefault();
				percent = (byte)valueOrDefault;
			}
			else
			{
				percent = saleEventConfig.Percent;
			}
			saleEventConfig2.Percent = (byte)percent;
			saleEventConfig2.Category = eventPercentages.DiscountCategory ?? saleEventConfig.Category;
			return saleEventConfig2;
		}
	}

	public GoldLotteryConfig GoldLottery
	{
		get
		{
			GoldLotteryConfig goldLotteryConfig = EventSwitchConfig(ref _goldLotteryFile, EventBlock2Files.GoldLottery, GoldLotteryConfig.Off);
			int? goldLotteryChance = EventPercentages.GoldLotteryChance;
			if (goldLotteryChance.HasValue)
			{
				int valueOrDefault = goldLotteryChance.GetValueOrDefault();
				return goldLotteryConfig with
				{
					ChancePercent = valueOrDefault
				};
			}
			return goldLotteryConfig;
		}
	}

	public CashReturnConfig CashReturn => EventSwitchConfig(ref _cashReturnFile, EventBlock3Files.CashReturn, CashReturnConfig.Off);

	public CashSpendConfig CashSpend => EventSwitchConfig(ref _cashSpendFile, EventBlock3Files.CashSpend, CashSpendConfig.Off);

	public NthPurchaseConfig NthPurchase => EventSwitchConfig(ref _nthPurchaseFile, EventBlock3Files.NthPurchase, NthPurchaseConfig.Off);

	public Enchant20Config Enchant20 => EventSwitchConfig(ref _enchant20File, EventBlock3Files.Enchant20, Enchant20Config.Off);

	public PremiumPackConfig PremiumPack => EventSwitchConfig(ref _premiumPackFile, EventBlock3Files.PremiumPack, PremiumPackConfig.Off);

	public bool EventNoticeActive
	{
		get
		{
			lock (_eventNoticeLock)
			{
				if (_eventNoticeFile == null)
				{
					_eventNoticeFile = new EventNoticeFile(Path.Combine(ConfigDirectory(), "aviso-evento.json"));
				}
				_eventNoticeFile.Reload();
				return _eventNoticeFile.Active;
			}
		}
	}

	public int EventStageRewardMapCount => _eventRulesCatalog?.StageRewards.Count ?? 0;

	public EventScheduleConfig? EventSchedule
	{
		get
		{
			lock (_scheduleLock)
			{
				if (_scheduleFile == null)
				{
					_scheduleFile = new EventScheduleFile(Path.Combine(ConfigDirectory(), "eventos-horario.json"));
				}
				_scheduleFile.Reload();
				return _scheduleFile.Current;
			}
		}
	}

	public EventSwitch SuperModeEvent => EventSwitchConfig(ref _superModeFile, (string d) => EventSwitchFiles.Switch(d, "evento-super-mode.json", "Super Mode"), EventSwitch.Off);

	public HotTimeConfig HotTime
	{
		get
		{
			HotTimeConfig hotTimeConfig = EventSwitchConfig(ref _hotTimeFile, EventSwitchFiles.HotTime, HotTimeConfig.Off);
			EventPercentages eventPercentages = EventPercentages;
			if (eventPercentages.HotTimeExp.HasValue || eventPercentages.HotTimeGold.HasValue)
			{
				return hotTimeConfig with
				{
					Exp = (eventPercentages.HotTimeExp ?? hotTimeConfig.Exp),
					Gold = (eventPercentages.HotTimeGold ?? hotTimeConfig.Gold)
				};
			}
			return hotTimeConfig;
		}
	}

	public EventPercentages EventPercentages
	{
		get
		{
			lock (_eventSwitchLock)
			{
				if (_eventPercentagesFile == null)
				{
					_eventPercentagesFile = new EventPercentagesFile(Path.Combine(ConfigDirectory(), "eventos-porcentajes.xml"));
				}
				_eventPercentagesFile.Reload();
				return _eventPercentagesFile.Current;
			}
		}
	}

	public OnePlusOneConfig OnePlusOne => EventSwitchConfig(ref _onePlusOneFile, EventSwitchFiles.OnePlusOne, OnePlusOneConfig.Off);

	public EventSwitch KillCountEvent => EventSwitchConfig(ref _killCountFile, (string d) => EventSwitchFiles.Switch(d, "evento-kill-count.json", "Kill count"), EventSwitch.Off);

	public EventSwitch EventTicketEvent => EventSwitchConfig(ref _eventTicketFile, (string d) => EventSwitchFiles.Switch(d, "evento-ticket.json", "Event ticket"), EventSwitch.Off);

	public ReferrerConfig Referrer => EventSwitchConfig(ref _referrerFile, EventSwitchFiles.Referrer, ReferrerConfig.Off);

	public bool SuperModeEventActive => SuperModeEvent.IsOn(DateTime.Now);

	public bool EventTicketsUnlimited => EventTicketEvent.IsOn(DateTime.Now);

	public bool LadderEnabled => _cfg.Ladder.Port > 0;

	public LetterEventConfig? LetterEvent
	{
		get
		{
			LetterEventConfig current;
			lock (_letterEventLock)
			{
				if (_letterEventFile == null)
				{
					_letterEventFile = new LetterEventFile(Path.Combine(ConfigDirectory(), "evento-letras.json"));
				}
				_letterEventFile.Reload();
				current = _letterEventFile.Current;
			}
			LetterEventConfig letterEventConfig = ApplySchedule(current);
			if (letterEventConfig != null)
			{
				int? letterDropChance = EventPercentages.LetterDropChance;
				if (letterDropChance.HasValue)
				{
					int valueOrDefault = letterDropChance.GetValueOrDefault();
					return letterEventConfig with
					{
						DropChance = valueOrDefault
					};
				}
			}
			return letterEventConfig;
		}
	}

	public bool LetterEventActive => LetterEvent?.Active ?? false;

	public LimitedSaleSchedule? LimitedSale => _limitedSaleFile?.Current;

	public LobbyAnnouncementsConfig? LobbyAnnouncements
	{
		get
		{
			lock (_lobbyAnnouncementsLock)
			{
				if (_lobbyAnnouncementsFile == null)
				{
					_lobbyAnnouncementsFile = new LobbyAnnouncementsFile(Path.Combine(ConfigDirectory(), "anuncios-lobby.json"));
				}
				_lobbyAnnouncementsFile.Reload();
				return _lobbyAnnouncementsFile.Current;
			}
		}
	}

	public int QuestDefinitionCount => _questCatalog?.Quests.Count ?? 0;

	public int StageCatalogCount => _stageCatalog.Count;

	internal async Task SendAchievements925Async(ClientSession session)
	{
		bool sent = false;
		try
		{
			AchievementCatalog achievementCatalog = _achievementCatalog;
			bool flag = achievementCatalog != null && session.GameInfoId > 0;
			AchievementSnapshot achievementSnapshot = default(AchievementSnapshot);
			if (flag)
			{
				achievementSnapshot = await LoadAchievementSnapshotAsync(session, achievementCatalog);
				flag = (object)achievementSnapshot != null;
			}
			if (flag)
			{
				foreach (byte[] item in AchievementFrames925.Lists(309, achievementSnapshot.Main))
				{
					session.SendEncryptedFrame(item);
				}
				foreach (byte[] item2 in AchievementFrames925.Lists(308, achievementSnapshot.Sub))
				{
					session.SendEncryptedFrame(item2);
				}
				session.SendEncryptedFrame(AchievementFrames925.Recent(achievementSnapshot.Recent));
				session.SendEncryptedFrame(AchievementFrames925.Title(achievementSnapshot.Title));
				session.SendEncryptedFrame(AchievementFrames925.Points(achievementSnapshot.Points));
				session.SendEncryptedFrame(AchievementFrames925.Status(307, 0));
				sent = true;
				Log.Info("achievement", "[{0}] cuenta={1}: {2}/{3} logros cumplidos, {4} puntos, título {5}{6}", session.Slot, session.GameInfoId, achievementSnapshot.Main.Count((AchievementProgressEntry e) => e.Completed), achievementSnapshot.Main.Count, achievementSnapshot.Points, achievementSnapshot.Title, (achievementSnapshot.NewlyCompleted.Count > 0) ? $", nuevos: {achievementSnapshot.NewlyCompleted.Count}" : "");
			}
		}
		catch (Exception ex)
		{
			Log.Error("achievement", "[{0}] lista de logros: {1}", session.Slot, ex.Message);
		}
		if (!sent)
		{
			session.SendEncryptedFrame(AchievementFrames925.Status(307, 1));
		}
	}

	internal async Task SetAchievementTitle925Async(ClientSession session, ushort title)
	{
		bool ok = false;
		try
		{
			AchievementCatalog achievementCatalog = _achievementCatalog;
			bool flag = achievementCatalog != null && session.GameInfoId > 0;
			AchievementSnapshot achievementSnapshot = default(AchievementSnapshot);
			if (flag)
			{
				achievementSnapshot = await LoadAchievementSnapshotAsync(session, achievementCatalog);
				flag = (object)achievementSnapshot != null;
			}
			bool flag2 = flag && (title == 0 || achievementSnapshot.Main.Any((AchievementProgressEntry e) => e.Id == title && e.Completed));
			if (flag2)
			{
				flag2 = await _db.SetAchievementTitleAsync(session.GameInfoId, title);
			}
			if (flag2)
			{
				session.SendEncryptedFrame(AchievementFrames925.Status(311, 0));
				session.SendEncryptedFrame(AchievementFrames925.Title(title));
				ok = true;
				Log.Info("achievement", "[{0}] cuenta={1}: título {2}", session.Slot, session.GameInfoId, title);
			}
		}
		catch (Exception ex)
		{
			Log.Error("achievement", "[{0}] título {1}: {2}", session.Slot, title, ex.Message);
		}
		if (!ok)
		{
			session.SendEncryptedFrame(AchievementFrames925.Status(311, 1));
		}
	}

	internal void RecordAchievement(ClientSession? session, AchievementCounterKey key, long amount = 1L)
	{
		if (session != null && session.GameInfoId > 0 && amount > 0)
		{
			_db.AddAchievementCounterAsync(session.GameInfoId, key, amount);
		}
	}

	private async Task<AchievementSnapshot?> LoadAchievementSnapshotAsync(ClientSession session, AchievementCatalog catalog)
	{
		WorldDatabase.AchievementState state = await _db.LoadAchievementStateAsync(session.GameInfoId);
		if ((object)state == null)
		{
			return null;
		}
		foreach (var (key, num) in await AchievementStateCountersAsync(session))
		{
			if (num > state.Counters.GetValueOrDefault(key))
			{
				state.Counters[key] = num;
				await _db.RaiseAchievementCounterAsync(session.GameInfoId, key, num);
			}
		}
		AchievementSnapshot snapshot = AchievementRules.Evaluate(catalog, state.Counters, state.Completions, state.Title, DateTime.Now);
		bool flag = snapshot.NewlyCompleted.Count > 0;
		if (flag)
		{
			flag = !(await _db.SaveAchievementCompletionsAsync(session.GameInfoId, snapshot.NewlyCompleted));
		}
		if (flag)
		{
			return null;
		}
		return snapshot;
	}

	internal void RecordKillAchievements(ClientSession killer, ClientSession victim, bool clanWarOpponent = false)
	{
		RecordAchievements(killer, AchievementRules.KillCounters(victim.CharClass, victim.Advance, clanWarOpponent));
	}

	internal void RecordAchievements(ClientSession? session, IEnumerable<AchievementCounterKey> keys)
	{
		foreach (AchievementCounterKey key in keys)
		{
			RecordAchievement(session, key, 1L);
		}
	}

	private async Task<IReadOnlyList<(AchievementCounterKey Key, long Value)>> AchievementStateCountersAsync(ClientSession session)
	{
		List<AchievementCharacterState> characters = new List<AchievementCharacterState>();
		List<int> creatureLevels = new List<int>();
		foreach (CharacterInfo character in await _db.LoadCharactersAsync(session.GameInfoId))
		{
			byte[] ranks = await _db.LoadStageRanksAsync(character.Id);
			List<UserItem> source = await _db.LoadItemsAsync(character.Id);
			characters.Add(new AchievementCharacterState(character.Class, character.Level, character.Advance, new byte[4] { character.Hit1, character.Hit2, character.Hit3, character.Hit4 }, ranks, source.Select((UserItem item) => item.Grade?.Grade ?? 1).ToList(), (from equip in source.Select(delegate(UserItem item)
				{
					ItemDef itemDef = FindItemDef(item.ItemId);
					return (itemDef == null) ? null : new AchievementEquip?(new AchievementEquip(itemDef.Type, itemDef.Shop == 2, item.DyeColor));
				})
				where equip.HasValue
				select equip.Value).ToList()));
			creatureLevels.AddRange(source.Where((UserItem item) => RecordLevel925.IsCreature(item.ItemId)).Select((Func<UserItem, int>)((UserItem item) => item.Level)));
		}
		foreach (StorageItem item in await _db.LoadStorageItemsAsync(session.GameInfoId))
		{
			if (RecordLevel925.IsCreature(item.ItemId))
			{
				creatureLevels.Add(item.Level);
			}
		}
		uint num = await _db.LoadEventPointsAsync(session.GameInfoId);
		return AchievementRules.StateCounters(characters, new AchievementAccountState(session.Gold, num, session.BagCount, creatureLevels));
	}

	internal void ObserveBot925Tunnel(ClientSession sender, byte[] body)
	{
		if (!Bot925TestMode)
		{
			return;
		}
		Field field = GetField(sender.FieldId);
		if (field == null || field.BotCount == 0)
		{
			return;
		}
		if (Tunnel925Bodies.TryReadMove(body, out var pose))
		{
			lock (field.SyncRoot)
			{
				PlayerRec playerRec = field.FindRec(sender);
				if (playerRec != null && playerRec.Slot == pose.Seat)
				{
					playerRec.Position = pose.Position;
					playerRec.Heading = pose.Heading;
				}
				return;
			}
		}
		if (Tunnel925Bodies.TryReadAnimation(body, out var seat, out var kind, out var animationId))
		{
			RegisterHumanAnimation(sender, new GameplayAnimationAction
			{
				Header = new GameplayActionHeader(785, (uint)Environment.TickCount64, seat),
				SourceEcho = seat,
				Kind = kind,
				Argument0 = animationId
			});
		}
	}

	private bool ActivateBot925Reservation(Field field, ClientSession host, BotManager.AddBotResult reservation)
	{
		if (Bots.ConfirmReservation(field, host, reservation))
		{
			return true;
		}
		Bots.RollbackReservation(field, reservation);
		return false;
	}

	private void SyncBot925TestBots(Field field)
	{
		long tickCount = Environment.TickCount64;
		List<(byte, byte[])> list = new List<(byte, byte[])>();
		List<(byte, byte, byte[])> list2 = new List<(byte, byte, byte[])>();
		List<IPEndPoint> list3 = new List<IPEndPoint>();
		List<(IPEndPoint, byte, byte[])> list4 = new List<(IPEndPoint, byte, byte[])>();
		lock (field.SyncRoot)
		{
			if (!field.IsCombatActive(tickCount))
			{
				return;
			}
			ResolveBot925Hits(field, tickCount, list, list2, list4);
			foreach (PlayerRec botSlot in field.BotSlots)
			{
				StepBot925(field, botSlot, tickCount, list);
			}
			PlayerRec[] slots = field.Slots;
			foreach (PlayerRec playerRec in slots)
			{
				if (playerRec.Session != null && playerRec.Occupied)
				{
					IPEndPoint iPEndPoint = playerRec.Session.UdpAdvertisedEndpoint ?? playerRec.Session.UdpEndpoint;
					if (iPEndPoint != null)
					{
						list3.Add(iPEndPoint);
					}
				}
			}
		}
		foreach (var (seat, tunnelBody) in list)
		{
			_bot925Udp.Value.Send(list3, seat, tunnelBody);
		}
		foreach (var (item, seat2, tunnelBody2) in list4)
		{
			_bot925Udp.Value.Send(new global::_003C_003Ez__ReadOnlySingleElementList<IPEndPoint>(item), seat2, tunnelBody2);
		}
		foreach (var (botSeat, attackerSeat, deathBody) in list2)
		{
			PublishBotKill(field, botSeat, attackerSeat, deathBody);
		}
	}

	private void ResolveBot925Hits(Field field, long now, List<(byte, byte[])> bodies, List<(byte, byte, byte[])> kills, List<(IPEndPoint, byte, byte[])> confirmations)
	{
		PlayerRec[] slots = field.Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Session == null)
			{
				continue;
			}
			int num = HumanBotDamagePolicy.ResolveMelee(playerRec);
			if (BotCombat.TryResolveHumanAttack(field, playerRec, now, num, out var hit))
			{
				BotPlayer bot = hit.BotRecord.Bot;
				byte b = (byte)hit.BotRecord.Slot;
				Bot925Track orCreateValue = _bot925Tracks.GetOrCreateValue(bot);
				orCreateValue.LastReactionAttack = playerRec.Combat.LastAttackAnimation;
				orCreateValue.LastReactionKnockdown = hit.Died;
				orCreateValue.Provoked = true;
				if (hit.Died)
				{
					orCreateValue.WaitingSince = now;
				}
				bot.BeginHitReaction(now);
				bodies.Add((b, Tunnel925Bodies.Vitals(b, bot.Health, 0)));
				bodies.Add((b, Tunnel925Bodies.DamageReaction(b, orCreateValue.LastReactionAttack, hit.Died)));
				IPEndPoint iPEndPoint = playerRec.Session.UdpAdvertisedEndpoint ?? playerRec.Session.UdpEndpoint;
				if (iPEndPoint != null)
				{
					confirmations.Add((iPEndPoint, b, Tunnel925Bodies.HitConfirmation(b)));
				}
				if (hit.Died)
				{
					bodies.Add((b, Tunnel925Bodies.Death(b, (byte)playerRec.Slot)));
					kills.Add((b, (byte)playerRec.Slot, ResolveBotDeath(field, playerRec, hit.BotRecord, bot, now)));
				}
				Log.Ok("bot-combat", "field={0} pruebas925 atacante={1} bot={2} daño={3} hp={4} muerto={5}", field.Id, playerRec.Slot, b, num, bot.Health, hit.Died);
			}
		}
	}

	private void StepBot925(Field field, PlayerRec record, long now, List<(byte, byte[])> bodies)
	{
		BotPlayer bot = record.Bot;
		byte b = (byte)record.Slot;
		Bot925Track orCreateValue = _bot925Tracks.GetOrCreateValue(bot);
		if (!EnterBot925Round(field, record, orCreateValue, now, bodies))
		{
			return;
		}
		if (bot.TryRespawn(now))
		{
			RespawnBot925(record, orCreateValue, now, bodies);
		}
		if (bot.Alive && now - orCreateValue.LastMoveMs >= 100)
		{
			Bot925Step bot925Step = ((bot.HitReactionUntilMs != 0L && !bot.TryFinishHitReaction(now)) ? new Bot925Step(bot.Position, bot.Heading, BotControls.None, Attack: false) : Bot925Pilot.Plan(bot.Position, bot.Heading, orCreateValue.Anchor.Value, IsBot925Duelist(field, record) ? NearestBot925Enemy(field, record) : null, (float)(now - orCreateValue.LastMoveMs) / 1000f, orCreateValue.Provoked));
			bot.ApplyEngineTransform(bot925Step.Position, bot925Step.Heading);
			record.Position = bot925Step.Position;
			record.Heading = bot925Step.Heading;
			if (bot.ShouldPublishControls(bot925Step.Controls))
			{
				bodies.Add((b, Tunnel925Bodies.NormalAnimation(b, BotMovement.AnimationForControls(bot925Step.Controls))));
			}
			ushort deltaMs = ((orCreateValue.LastMoveMs == 0L) ? ushort.MaxValue : ((ushort)Math.Min(now - orCreateValue.LastMoveMs, 65534L)));
			bodies.Add((b, Tunnel925Bodies.Move(b, deltaMs, bot925Step.Position, bot925Step.Heading, bot925Step.Controls)));
			orCreateValue.LastMoveMs = now;
			if (bot925Step.Attack && bot.TryStartAttack(now))
			{
				bodies.Add((b, Tunnel925Bodies.Attack(b, Bot925AttackIds[(uint)bot.NextAttackVariant()])));
			}
			AppendBot925Timers(b, orCreateValue, now, bodies);
		}
	}

	private static void AppendBot925Timers(byte seat, Bot925Track track, long now, List<(byte, byte[])> bodies)
	{
		if (track.ProtectionEndsAtMs != 0L && now >= track.ProtectionEndsAtMs)
		{
			track.ProtectionEndsAtMs = 0L;
			bodies.Add((seat, Tunnel925Bodies.SpawnProtection(seat, expired: true)));
		}
		if (now - track.LastHeartbeatMs >= 50000)
		{
			track.LastHeartbeatMs = now;
			bodies.Add((seat, Tunnel925Bodies.Heartbeat(seat)));
		}
	}

	private static bool EnterBot925Round(Field field, PlayerRec record, Bot925Track track, long now, List<(byte, byte[])> bodies)
	{
		(Guid, byte) tuple = (field.MatchId, field.Round);
		var (guid, b) = track.RoundKey;
		var (guid2, b2) = tuple;
		if (guid == guid2 && b == b2 && track.Anchor.HasValue)
		{
			return true;
		}
		BotVector? anchor = track.Anchor;
		if (!anchor.HasValue)
		{
			track.Anchor = FirstBot925Anchor(field, record);
		}
		if (!track.Anchor.HasValue)
		{
			return false;
		}
		track.RoundKey = tuple;
		track.LastMoveMs = 0L;
		track.WaitingSince = now + BotOrdinal(field, record);
		track.Provoked = false;
		bodies.Add(((byte)record.Slot, Tunnel925Bodies.Loaded((byte)record.Slot)));
		PlaceBot925AtAnchor(record, track, now, bodies);
		return true;
	}

	private static void RespawnBot925(PlayerRec record, Bot925Track track, long now, List<(byte, byte[])> bodies)
	{
		record.Dead = false;
		record.State = 4;
		track.Provoked = false;
		PlaceBot925AtAnchor(record, track, now, bodies, Tunnel925Bodies.DamageReaction((byte)record.Slot, track.LastReactionAttack, track.LastReactionKnockdown));
		Log.Ok("bot-combat", "pruebas925 bot={0} reaparece hp={1}", record.Slot, record.Bot.Health);
	}

	private static void PlaceBot925AtAnchor(PlayerRec record, Bot925Track track, long now, List<(byte, byte[])> bodies, byte[]? reaction = null)
	{
		BotPlayer bot = record.Bot;
		byte b = (byte)record.Slot;
		BotVector value = track.Anchor.Value;
		bot.ApplyEngineTransform(value, bot.Heading);
		record.Position = value;
		track.ProtectionEndsAtMs = now + 6000;
		bodies.Add((b, Tunnel925Bodies.Vitals(b, bot.Health, 0)));
		if (reaction != null)
		{
			bodies.Add((b, reaction));
		}
		bodies.Add((b, Tunnel925Bodies.SpawnProtection(b, expired: false)));
	}

	private static int BotOrdinal(Field field, PlayerRec bot)
	{
		PlayerRec bot2 = bot;
		return field.BotSlots.TakeWhile((PlayerRec other) => other != bot2).Count();
	}

	private static BotVector? FirstBot925Anchor(Field field, PlayerRec bot)
	{
		PlayerRec[] slots = field.Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Session != null && playerRec.Playing && playerRec.Position != BotVector.Zero)
			{
				return Bot925Pilot.AnchorAhead(playerRec.Position, playerRec.Heading, BotOrdinal(field, bot), field.BotSlots.Count());
			}
		}
		return null;
	}

	private bool IsBot925Duelist(Field field, PlayerRec record)
	{
		return (from other in field.BotSlots
			where other.Bot.Alive
			orderby _bot925Tracks.GetOrCreateValue(other.Bot).WaitingSince
			select other).FirstOrDefault() == record;
	}

	private static Bot925Foe? NearestBot925Enemy(Field field, PlayerRec bot)
	{
		Bot925Foe? result = null;
		float num = float.MaxValue;
		PlayerRec[] slots = field.Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Session != null && playerRec.Playing && !playerRec.Dead && playerRec.Team != bot.Team && !(playerRec.Position == BotVector.Zero))
			{
				float num2 = playerRec.Position.HorizontalDistanceTo(bot.Position);
				if (num2 < num)
				{
					num = num2;
					result = new Bot925Foe(playerRec.Position, playerRec.Heading);
				}
			}
		}
		return result;
	}

	internal bool RegisterHumanAnimation(ClientSession sender, GameplayAnimationAction animation)
	{
		Field field = GetField(sender.FieldId);
		if (field == null)
		{
			return false;
		}
		lock (field.SyncRoot)
		{
			PlayerRec playerRec = field.FindRec(sender);
			if (playerRec == null)
			{
				return false;
			}
			long tickCount = Environment.TickCount64;
			if (animation.Kind != PlayerAnimationKind.Attack)
			{
				playerRec.Combat.ReleaseAttackAnimation();
				return false;
			}
			return field.IsCombatActive(tickCount) && playerRec.Combat.TryOpenAttack(animation.Header.Sequence, tickCount, animation.Argument0);
		}
	}

	private void ResolveNativeBotCombat(Field field)
	{
		List<BotCombatOutcome> list = new List<BotCombatOutcome>();
		List<BotHumanCombatOutcome> list2 = new List<BotHumanCombatOutcome>();
		List<HumanRespawnOutcome> list3 = new List<HumanRespawnOutcome>();
		List<byte[]> list4 = new List<byte[]>();
		bool flag;
		lock (field.SyncRoot)
		{
			long tickCount = Environment.TickCount64;
			flag = RespawnDueBots(field, tickCount, list4);
			CaptureHumanRespawns(field, tickCount, list3);
			PlayerRec[] slots = field.Slots;
			foreach (PlayerRec attacker in slots)
			{
				BotCombatOutcome? botCombatOutcome = TryResolveHumanHit(field, attacker, tickCount);
				if (botCombatOutcome.HasValue)
				{
					list.Add(botCombatOutcome.Value);
				}
				BotHumanCombatOutcome? botHumanCombatOutcome = TryResolveBotHit(field, attacker, tickCount);
				if (botHumanCombatOutcome.HasValue)
				{
					list2.Add(botHumanCombatOutcome.Value);
				}
			}
		}
		foreach (BotCombatOutcome item in list)
		{
			PublishCombatOutcome(field, item);
		}
		foreach (BotHumanCombatOutcome item2 in list2)
		{
			PublishHumanCombatOutcome(field, item2);
		}
		foreach (HumanRespawnOutcome item3 in list3)
		{
			PublishHumanRespawn(field, item3);
		}
		foreach (byte[] item4 in list4)
		{
			PublishBotGameplay(field, item4);
		}
		if (flag || list.Count > 0)
		{
			Bots.PublishBotLifecycles(field);
		}
	}

	private static BotCombatOutcome? TryResolveHumanHit(Field field, PlayerRec attacker, long now)
	{
		int damage = HumanBotDamagePolicy.ResolveMelee(attacker);
		if (!BotCombat.TryResolveHumanAttack(field, attacker, now, damage, out var hit))
		{
			return null;
		}
		BotPlayer bot = hit.BotRecord.Bot;
		bot.BeginHitReaction(now);
		byte b = (byte)hit.BotRecord.Slot;
		byte[] attackerVitals = ApplyGemHit(attacker, bot, b, damage, now);
		byte[] vitalsEvent = ServerCombatDatagrams.Vitals(new ServerVitalsEvent(b, b, ++bot.MoveSeq), bot.Health, 0);
		byte[] reactionPacket = BotMovement.SynthesizeDamage(b, ++bot.MoveSeq, bot.NextDamageReaction(hit.Died));
		BotVector direction = (hit.BotRecord.Position - attacker.Position).Normalized();
		byte[] deathEvent = (hit.Died ? ServerCombatDatagrams.Death(new ServerDeathEvent(b, b, ++bot.MoveSeq, direction)) : null);
		byte[] deathBody = (hit.Died ? ResolveBotDeath(field, attacker, hit.BotRecord, bot, now) : null);
		return new BotCombatOutcome((byte)attacker.Slot, b, damage, bot.Health, vitalsEvent, reactionPacket, deathEvent, deathBody, hit.Died, attackerVitals);
	}

	private static byte[]? ApplyGemHit(PlayerRec attacker, BotPlayer bot, byte botSeat, int damage, long now)
	{
		EquipmentCombatBonus equipment = attacker.Equipment;
		switch (EquipmentCombatRules.RollHit(equipment, Random.Shared.Next))
		{
		case GemHitEffect.Freeze:
			bot.ApplyFreeze(now);
			break;
		case GemHitEffect.Slow:
			bot.ApplySlow(now);
			break;
		}
		if (!attacker.Vitals.Heal(EquipmentCombatRules.Lifesteal(equipment, damage)))
		{
			return null;
		}
		return ServerCombatDatagrams.Vitals(new ServerVitalsEvent(botSeat, (byte)attacker.Slot, ++bot.MoveSeq), attacker.Vitals);
	}

	private static byte[] ResolveBotDeath(Field field, PlayerRec attacker, PlayerRec victim, BotPlayer bot, long now)
	{
		DeathReportResult deathReportResult = field.ApplyReportedDeath(victim.Slot, attacker.Slot, 8);
		if (!deathReportResult.Processed)
		{
			throw new InvalidOperationException("Morte confirmada del bot no fue aceita pelo field.");
		}
		bot.ScheduleRespawn(now, BotRespawnPolicy.DelayMs(field.Mode));
		return FieldLifecycleFrames.Death((byte)victim.Slot, 8, (byte)attacker.Slot, deathReportResult.ScoreA, deathReportResult.ScoreB);
	}

	private static BotHumanCombatOutcome? TryResolveBotHit(Field field, PlayerRec attacker, long now)
	{
		BotPlayer bot = attacker.Bot;
		if (bot == null)
		{
			return null;
		}
		int damage = BotHumanDamagePolicy.ResolveMelee(bot);
		if (!BotCombat.TryResolveBotAttack(field, attacker, now, damage, out var hit))
		{
			return null;
		}
		PlayerRec humanRecord = hit.HumanRecord;
		if (!hit.Damage.Died && EquipmentCombatRules.RollFear(humanRecord.Equipment, Random.Shared.Next))
		{
			bot.ApplyFear(now);
		}
		BotVector direction = (humanRecord.Position - attacker.Position).Normalized();
		byte[] animation = BotMovement.SynthesizeDamage((byte)humanRecord.Slot, ++bot.MoveSeq, bot.NextDamageReaction(hit.Damage.Died));
		byte[] damageEvent = ServerCombatDatagrams.Damage(new ServerDamageEvent((byte)attacker.Slot, (byte)humanRecord.Slot, ++bot.MoveSeq, hit.Damage.Damage, direction));
		byte[] vitalsEvent = ServerCombatDatagrams.Vitals(new ServerVitalsEvent((byte)attacker.Slot, (byte)humanRecord.Slot, ++bot.MoveSeq), humanRecord.Vitals);
		byte[] deathEvent = null;
		byte[] deathBody = null;
		if (hit.Damage.Died)
		{
			deathEvent = ServerCombatDatagrams.Death(new ServerDeathEvent((byte)attacker.Slot, (byte)humanRecord.Slot, ++bot.MoveSeq, direction));
			deathBody = ResolveHumanDeath(field, attacker, humanRecord, now);
		}
		return new BotHumanCombatOutcome((byte)attacker.Slot, (byte)humanRecord.Slot, hit.Damage, animation, damageEvent, vitalsEvent, deathEvent, deathBody);
	}

	private static byte[] ResolveHumanDeath(Field field, PlayerRec attacker, PlayerRec victim, long now)
	{
		DeathReportResult deathReportResult = field.ApplyReportedDeath(victim.Slot, attacker.Slot, 8);
		if (!deathReportResult.Processed)
		{
			throw new InvalidOperationException("Morte autoritativa del humano no fue aceita pelo field.");
		}
		victim.Dead = true;
		victim.Vitals.ScheduleRespawn(now, BotRespawnPolicy.DelayMs(field.Mode));
		return FieldLifecycleFrames.Death((byte)victim.Slot, 8, (byte)attacker.Slot, deathReportResult.ScoreA, deathReportResult.ScoreB);
	}

	private static bool RespawnDueBots(Field field, long now, List<byte[]> vitals)
	{
		if (!field.IsCombatActive(now))
		{
			return false;
		}
		bool result = false;
		foreach (PlayerRec botSlot in field.BotSlots)
		{
			if (botSlot.Bot.TryRespawn(now))
			{
				botSlot.Dead = false;
				botSlot.State = 4;
				result = true;
				vitals.Add(ServerCombatDatagrams.Vitals(new ServerVitalsEvent((byte)botSlot.Slot, (byte)botSlot.Slot, ++botSlot.Bot.MoveSeq), botSlot.Bot.Health, 0));
				Log.Ok("bot-combat", "field={0} bot={1} respawn hp={2}/{3}", field.Id, botSlot.Slot, botSlot.Bot.Health, botSlot.Bot.MaxHealth);
			}
		}
		return result;
	}

	private static void CaptureHumanRespawns(Field field, long now, List<HumanRespawnOutcome> outcomes)
	{
		if (!field.IsCombatActive(now))
		{
			return;
		}
		PlayerRec[] slots = field.Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Session != null && playerRec.Dead && playerRec.Vitals.RespawnAtMs != 0L && now >= playerRec.Vitals.RespawnAtMs)
			{
				PlayerRec playerRec2 = field.RecAt(playerRec.Vitals.LastDamageSourceSeat);
				BotPlayer botPlayer = playerRec2?.Bot;
				if (botPlayer != null && playerRec.Vitals.TryRespawn(now))
				{
					playerRec.Dead = false;
					playerRec.State = 4;
					outcomes.Add(new HumanRespawnOutcome((byte)playerRec.Slot, ServerCombatDatagrams.Respawn((byte)playerRec.Slot, ++botPlayer.MoveSeq), ServerCombatDatagrams.Vitals(new ServerVitalsEvent((byte)playerRec2.Slot, (byte)playerRec.Slot, ++botPlayer.MoveSeq), playerRec.Vitals)));
				}
			}
		}
	}

	private void PublishCombatOutcome(Field field, BotCombatOutcome outcome)
	{
		PublishBotGameplay(field, outcome.VitalsEvent);
		PublishBotGameplay(field, outcome.ReactionPacket);
		if (outcome.AttackerVitals != null)
		{
			PublishBotGameplay(field, outcome.AttackerVitals);
		}
		if (outcome.DeathEvent != null)
		{
			PublishBotGameplay(field, outcome.DeathEvent);
		}
		if (outcome.DeathBody != null)
		{
			PublishBotKill(field, outcome.BotSeat, outcome.AttackerSeat, outcome.DeathBody);
		}
		Log.Ok("bot-combat", "field={0} attacker={1} bot={2} damage={3} hp={4} died={5}", field.Id, outcome.AttackerSeat, outcome.BotSeat, outcome.Damage, outcome.RemainingHealth, outcome.Died);
	}

	private void PublishBotKill(Field field, byte botSeat, byte attackerSeat, byte[] deathBody)
	{
		field.BroadcastFieldPlaying(79, deathBody);
		if (field.Phase == MatchPhase.RoundEnd)
		{
			field.BroadcastFieldPlaying(74, field.Build0x4a());
		}
		CreditQuestKill(field, botSeat, attackerSeat);
		CreditKillRanking(field, botSeat, attackerSeat);
		DropEventLetter(field, botSeat);
	}

	private void PublishHumanCombatOutcome(Field field, BotHumanCombatOutcome outcome)
	{
		PublishBotGameplay(field, outcome.Animation);
		PublishBotGameplay(field, outcome.DamageEvent);
		PublishBotGameplay(field, outcome.VitalsEvent);
		if (outcome.DeathEvent != null)
		{
			PublishBotGameplay(field, outcome.DeathEvent);
		}
		if (outcome.DeathBody != null)
		{
			field.BroadcastFieldPlaying(79, outcome.DeathBody);
			if (field.Phase == MatchPhase.RoundEnd)
			{
				field.BroadcastFieldPlaying(74, field.Build0x4a());
			}
			DropEventLetter(field, outcome.VictimSeat);
		}
		Log.Ok("bot-combat", "field={0} bot={1} victim={2} damage={3} hp={4} ap={5} died={6}", field.Id, outcome.BotSeat, outcome.VictimSeat, outcome.Damage.Damage, outcome.Damage.RemainingHp, outcome.Damage.RemainingAp, outcome.Damage.Died);
	}

	private void PublishHumanRespawn(Field field, HumanRespawnOutcome outcome)
	{
		PublishBotGameplay(field, outcome.RespawnEvent);
		PublishBotGameplay(field, outcome.VitalsEvent);
		Log.Ok("bot-combat", "field={0} humano={1} respawn autoritativo", field.Id, outcome.VictimSeat);
	}

	private void PublishBotGameplay(Field field, byte[] packet)
	{
		if (_udpGame == null)
		{
			return;
		}
		List<PlayerRec> list = new List<PlayerRec>();
		lock (field.SyncRoot)
		{
			PlayerRec[] slots = field.Slots;
			foreach (PlayerRec playerRec in slots)
			{
				if (playerRec.Session != null && playerRec.Occupied)
				{
					list.Add(playerRec);
				}
			}
		}
		foreach (PlayerRec item in list)
		{
			_udpGame.SendBotGameplay(item, packet);
		}
	}

	public async Task AddNativeBotsAsync(Field field, ClientSession host, BotDifficulty difficulty, int count)
	{
		if (!_botEngine.Enabled && !Bot925TestMode)
		{
			WhisperSystem(host, "no fue possivel agregar bot: Bot Engine Host desactivado");
			return;
		}
		int targetCount;
		lock (field.SyncRoot)
		{
			targetCount = Math.Min(count, _cfg.BotEngine.MaxBotsPerField - field.BotCount);
		}
		if (targetCount <= 0)
		{
			WhisperSystem(host, "no fue possivel agregar bot: límite nativo alcanzado");
			return;
		}
		int added = 0;
		string failure = "";
		for (int index = 0; index < targetCount; index++)
		{
			BotManager.AddBotResult reservation = Bots.ReserveBot(field, host, difficulty);
			if (!reservation.Ok)
			{
				failure = reservation.Message;
				break;
			}
			if (!Bots.PublishReservation(field, host, reservation))
			{
				Bots.RollbackReservation(field, reservation);
				failure = "a sala mudou de estado";
				break;
			}
			if (!(await ActivateReservationAsync(field, host, reservation).ConfigureAwait(continueOnCapturedContext: false)))
			{
				failure = "Bot Engine Host indisponivel";
				break;
			}
			added++;
		}
		WhisperSystem(host, (added > 0) ? $"{added} bot(s) {(Bot925TestMode ? "de prueba v925" : "nativo(s)")} adicionado(s) ({difficulty})" : ("no fue possivel agregar bot: " + failure));
	}

	private async Task<bool> ActivateReservationAsync(Field field, ClientSession host, BotManager.AddBotResult reservation)
	{
		if (Bot925TestMode)
		{
			return ActivateBot925Reservation(field, host, reservation);
		}
		bool result = default(bool);
		object obj;
		int num;
		try
		{
			CancellationToken cancellationToken = _cts?.Token ?? CancellationToken.None;
			await _botEngine.AddBotAsync(field, (byte)reservation.Seat, reservation.Bot, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			if (Bots.ConfirmReservation(field, host, reservation))
			{
				result = true;
				return result;
			}
			throw new InvalidOperationException("La reserva venció durante el inicio.");
		}
		catch (Exception ex)
		{
			obj = ex;
			num = 1;
		}
		if (num != 1)
		{
			return result;
		}
		Exception ex2 = (Exception)obj;
		Log.Error("bot-engine", "field={0} admisión nativa falló: {1}", field.Id, ex2.Message);
		Bots.RollbackReservation(field, reservation);
		await DisableNativeBotsAsync(field).ConfigureAwait(continueOnCapturedContext: false);
		return false;
	}

	private async Task SyncNativeBotsAsync(Field field, CancellationToken cancellationToken)
	{
		if (Bot925TestMode)
		{
			SyncBot925TestBots(field);
		}
		else if (await _botEngine.TickFieldAsync(field, cancellationToken).ConfigureAwait(continueOnCapturedContext: false))
		{
			PublishNativeBotSnapshots(field);
			ResolveNativeBotCombat(field);
		}
		else
		{
			Bots.RemoveAllBots(field);
			Log.Warn("bot-engine", "field={0} bots eliminados después de error del host", field.Id);
		}
	}

	private async Task DisableNativeBotsAsync(Field field)
	{
		await _botEngine.StopFieldAsync(field.Id, CancellationToken.None).ConfigureAwait(continueOnCapturedContext: false);
		Bots.RemoveAllBots(field);
	}

	private void PublishNativeBotSnapshots(Field field)
	{
		if (_udpGame == null)
		{
			return;
		}
		long tickCount = Environment.TickCount64;
		List<(PlayerRec, byte[])> list = new List<(PlayerRec, byte[])>();
		lock (field.SyncRoot)
		{
			if (!field.IsCombatActive(tickCount))
			{
				return;
			}
			PlayerRec[] array = Array.FindAll(field.Slots, (PlayerRec record) => record.Session != null && record.Occupied);
			foreach (PlayerRec botSlot in field.BotSlots)
			{
				BotPlayer bot = botSlot.Bot;
				if (!bot.EngineAttached)
				{
					continue;
				}
				foreach (byte[] item2 in BuildNativePackets(field.Id, botSlot, bot, tickCount))
				{
					PlayerRec[] array2 = array;
					foreach (PlayerRec item in array2)
					{
						list.Add((item, item2));
					}
				}
			}
		}
		foreach (var (target, datagram) in list)
		{
			_udpGame.SendBotGameplay(target, datagram);
		}
	}

	[IteratorStateMachine(typeof(_003CBuildNativePackets_003Ed__54))]
	private static IEnumerable<byte[]> BuildNativePackets(int fieldId, PlayerRec record, BotPlayer bot, long nowMs)
	{
		//yield-return decompiler failed: Unexpected instruction in Iterator.Dispose()
		return new _003CBuildNativePackets_003Ed__54(-2)
		{
			_003C_003E3__fieldId = fieldId,
			_003C_003E3__record = record,
			_003C_003E3__bot = bot,
			_003C_003E3__nowMs = nowMs
		};
	}

	private void StopNativeBots(int fieldId)
	{
		StopNativeBotsLoggedAsync(fieldId);
	}

	private async Task StopNativeBotsLoggedAsync(int fieldId)
	{
		try
		{
			await _botEngine.StopFieldAsync(fieldId, CancellationToken.None).ConfigureAwait(continueOnCapturedContext: false);
		}
		catch (Exception ex)
		{
			Log.Warn("bot-engine", "field={0} falló al encerrar: {1}", fieldId, ex.Message);
		}
	}

	public async Task<byte> OpenBoxAsync(ClientSession session, byte cell, int itemId)
	{
		ClientSession session2 = session;
		if (BoxContentRules.GoesToPost(itemId))
		{
			return 1;
		}
		var (result, prizes) = ResolveBox(session2, cell, itemId);
		if (prizes == null)
		{
			return result;
		}
		bool keyed = itemId == 10194;
		bool flag = keyed;
		if (flag)
		{
			flag = !(await ChangeLuckyKeysAsync(session2, -1));
		}
		if (flag)
		{
			return 1;
		}
		if (await UnderCharacterLockAsync(session2, () => _db.UnpackSetInStorageAsync(session2.GameInfoId, new StorageItem(session2.BoxRowId[cell], itemId, session2.BoxLevel[cell], cell, 0, 0, Posted: false, 0, 0L), prizes, StorageCapacity(session2), inheritBoxState: false)) == 0)
		{
			if (keyed)
			{
				await ChangeLuckyKeysAsync(session2, 1);
			}
			return 3;
		}
		Log.Ok("shop", "[{0}] caja {1} abierta en casilla {2}: [{3}]", session2.Slot, itemId, cell, string.Join(",", prizes));
		return 0;
	}

	public async Task<bool> PostBoxAsync(ClientSession session, byte cell, int itemId)
	{
		ClientSession session2 = session;
		if (!BoxContentRules.GoesToPost(itemId))
		{
			return false;
		}
		List<int> prizes = ResolveBox(session2, cell, itemId).Prizes;
		bool flag = prizes != null;
		if (flag)
		{
			flag = await UnderCharacterLockAsync(session2, () => _db.PostPackageAsync(session2.GameInfoId, StorageCell(session2, cell, itemId), prizes));
		}
		return flag;
	}

	private (byte Status, List<int>? Prizes) ResolveBox(ClientSession session, byte cell, int itemId)
	{
		BoxSpec boxSpec = BoxContentRules.For(itemId);
		if (boxSpec == null || session.GameInfoId <= 0 || !BoxCellHolds(session, cell, itemId))
		{
			return (Status: 1, Prizes: null);
		}
		if (session.CharLevel < boxSpec.MinLevel)
		{
			return (Status: 15, Prizes: null);
		}
		List<int> list = BoxPrizeResolver.Resolve(boxSpec, _itemDefs, session.CharClass, RCashBagRules.SecureUnit);
		if (list != null && list.Count > 0)
		{
			return (Status: 0, Prizes: list);
		}
		Log.Warn("shop", "[{0}] caja {1}: contenido sin resolver en el catálogo", session.Slot, itemId);
		return (Status: 1, Prizes: null);
	}

	public bool EnterChannelLobby(ClientSession session)
	{
		LoginActiveSync925.Apply(session);
		CharSelectAutoSync925.Apply(session);
		Channel channel = null;
		byte channelSlot = byte.MaxValue;
		foreach (Channel channel2 in Channels)
		{
			if ((session.ChannelId < 0 || channel2.Id == session.ChannelId) && channel2.TryJoin(session.Slot, out channelSlot))
			{
				channel = channel2;
				break;
			}
		}
		if (channel == null)
		{
			return false;
		}
		session.ChannelId = channel.Id;
		session.ChannelSlot = channelSlot;
		session.Status = 2;
		byte[] frame = LobbyFrames.SessionInfo(channelSlot, WorldSlot(session), PresenceOf(session));
		BroadcastChannel(channel, frame, 2);
		SendChannelSnapshot(session, 100);
		session.SendCreatureCombo();
		session.ClaimCreatureComboGiftAsync();
		Log.Info("channel", "[{0}] entró al canal {1}, slot local {2}", session.Slot, channel.Id, channelSlot);
		return true;
	}

	public void SendChannelState(ClientSession session, bool includeSelfPresence)
	{
		ClientSession session2 = session;
		if (Channels.Find((Channel candidate) => candidate.Id == session2.ChannelId) != null && session2.ChannelSlot != byte.MaxValue)
		{
			if (includeSelfPresence)
			{
				session2.SendEncryptedFrame(LobbyFrames.SessionInfo(session2.ChannelSlot, WorldSlot(session2), PresenceOf(session2)));
			}
			SendChannelSnapshot(session2, 100);
		}
	}

	public void SendChannelSnapshot(ClientSession session, int maxMembers)
	{
		ClientSession session2 = session;
		Channel channel = Channels.Find((Channel candidate) => candidate.Id == session2.ChannelId);
		if (channel != null)
		{
			ChannelMemberRecord[] members = SnapshotChannelMembers(channel, maxMembers);
			session2.SendEncryptedFrame(LobbyFrames.ChannelList(channel.Type, channel.OwnerSlot, channel.Name, channel.Password, members));
		}
	}

	public void LeaveChannel(ClientSession session, bool notify)
	{
		ClientSession session2 = session;
		Channel channel = Channels.Find((Channel candidate) => candidate.Id == session2.ChannelId);
		if (channel == null || !channel.TryLeave(session2.Slot, out var result))
		{
			return;
		}
		session2.ChannelId = -1;
		session2.ChannelSlot = byte.MaxValue;
		if (notify)
		{
			BroadcastChannel(channel, LobbyFrames.ChannelExit(result.ChannelSlot), 2);
			if (result.NewOwnerSlot.HasValue)
			{
				BroadcastChannel(channel, LobbyFrames.ChannelOwner(result.NewOwnerSlot.Value), 2);
			}
		}
		Log.Info("channel", "[{0}] salió del canal {1}, slot local {2}", session2.Slot, channel.Id, result.ChannelSlot);
	}

	public void BroadcastChannelChat(ClientSession sender, string text)
	{
		ClientSession sender2 = sender;
		Channel channel = Channels.Find((Channel candidate) => candidate.Id == sender2.ChannelId);
		if (channel != null && sender2.ChannelSlot != byte.MaxValue)
		{
			BroadcastChannel(channel, LobbyFrames.ChannelChat(sender2.ChannelSlot, text), 2);
		}
	}

	private ChannelMemberRecord[] SnapshotChannelMembers(Channel channel, int maxMembers)
	{
		ChannelMemberSlot[] array = channel.Snapshot();
		int num = Math.Min(Math.Clamp(maxMembers, 0, 100), array.Length);
		int num2 = ((array.Length > num && num > 0) ? Random.Shared.Next(array.Length) : 0);
		List<ChannelMemberRecord> list = new List<ChannelMemberRecord>(num);
		for (int i = 0; i < array.Length; i++)
		{
			if (list.Count >= num)
			{
				break;
			}
			ChannelMemberSlot channelMemberSlot = array[(num2 + i) % array.Length];
			ClientSession session = GetSession(channelMemberSlot.SessionSlot);
			if (session != null)
			{
				list.Add(new ChannelMemberRecord(channelMemberSlot.ChannelSlot, WorldSlot(session), PresenceOf(session)));
			}
		}
		return list.ToArray();
	}

	private void BroadcastChannel(Channel channel, byte[] frame, byte requiredStatus)
	{
		ChannelMemberSlot[] array = channel.Snapshot();
		foreach (ChannelMemberSlot channelMemberSlot in array)
		{
			ClientSession session = GetSession(channelMemberSlot.SessionSlot);
			if (session?.Status == requiredStatus)
			{
				session.SendEncryptedFrame(frame);
			}
		}
	}

	private static ushort WorldSlot(ClientSession session)
	{
		return session.Slot;
	}

	private static ChannelPresenceRecord PresenceOf(ClientSession session)
	{
		return new ChannelPresenceRecord(session.CharName, Math.Max((byte)1, session.CharLevel), session.SubStatus, session.ClanId, session.SeatClan().Emblem);
	}

	internal StageReward? StageBaseReward(StageContentDefinition content, byte rank, byte previousBestRank)
	{
		if (!ChaosDungeonRules.IsChaosGoal(content.Goal))
		{
			return StageRewardPolicy.Calculate(content, rank, previousBestRank);
		}
		return ChaosDungeonRules.Reward(ChaosDungeon, content.Id, rank);
	}

	internal async Task DeliverChaosDungeonItemsAsync(ClientSession session, byte stageId)
	{
		ClientSession session2 = session;
		ChaosDungeonStage stage = ChaosDungeonRules.FindStage(ChaosDungeon, stageId);
		if ((object)stage == null || session2.GameInfoId <= 0)
		{
			return;
		}
		IReadOnlyList<int> items = ChaosDungeonRules.RollItems(stage, RCashBagRules.SecureUnit);
		foreach (int itemId in items)
		{
			if (FindItemDef(itemId) == null)
			{
				Log.Warn("stage", "[{0}] chaos dungeon {1}: objeto {2} ausente del catálogo, no se envía", session2.Slot, stageId, itemId);
			}
			else if (await UnderCharacterLockAsync(session2, () => _db.PostPresentAsync(session2.GameInfoId, itemId, "chaos")))
			{
				if (ChaosDungeon?.Notify ?? false)
				{
					session2.SendEncryptedFrame(EffectFrames925.TicketsAdded((ushort)itemId, 1));
				}
				Log.Ok("stage", "[{0}] chaos dungeon {1}: objeto {2} al correo", session2.Slot, stageId, itemId);
			}
		}
		if (items.Count == 0 && stage.ItemCount > 0)
		{
			Log.Info("stage", "[{0}] chaos dungeon {1}: sin objetos con peso, sólo exp/oro", session2.Slot, stageId);
		}
	}

	public Task<CharacterIdentityLookupResult> FindCharacterIdentityAsync(string characterName)
	{
		return _db.FindCharacterIdentityAsync(characterName);
	}

	public async Task<CharacterCreateResult> CreateCharacterAsync(ClientSession session, string name, byte charClass, byte slot)
	{
		if (!CharacterLifecycleRules.CanCreate(session.GameInfoId, session.ActiveCharId, charClass, slot, session.CharacterSlotCount) || !LegacyIdentity.IsValidCharacterName(name) || GmNameTag.IsTagged(name))
		{
			return new CharacterCreateResult(CharacterCreateStatus.Failed);
		}
		await _characterNameLock.WaitAsync();
		SemaphoreSlim accountLock = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await accountLock.WaitAsync();
		try
		{
			CharacterCreateResult result = await _db.CreateCharacterAsync(session.GameInfoId, name, charClass, slot, Config.Dualist.RequiredLevel);
			if (result.Status != 0)
			{
				return result;
			}
			await RefreshCharacterSelectIdentityAsync(session);
			Log.Ok("character", "[{0}] creó el personaje '{1}' id={2} class={3} slot={4}", session.Slot, name, result.Character.Id, charClass, slot);
			return result;
		}
		finally
		{
			accountLock.Release();
			_characterNameLock.Release();
		}
	}

	public async Task<CharacterStateClearResult> ClearCharacterStateAsync(ClientSession session, byte paymentType, ushort paymentValue)
	{
		CharacterPayment payment = BuildCharacterPayment(session, paymentType, paymentValue);
		if (session.GameInfoId <= 0 || session.ActiveCharId <= 0 || payment == null)
		{
			return new CharacterStateClearResult(CharacterStateClearStatus.Failed, 0, 0, 0);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		checked
		{
			try
			{
				CharacterStateClearResult result = await _db.ClearCharacterStateAsync(session.GameInfoId, session.UserId, session.ActiveCharId, payment);
				if (result.Status != 0)
				{
					return result;
				}
				if (payment.UsesCoupon)
				{
					session.ClearBoxCell((byte)payment.Slot);
				}
				session.Cash = (uint)result.Cash;
				session.CharLevelPoint = result.LevelPoint;
				session.PowerLevelPoint = result.PowerLevelPoint;
				Array.Clear(session.Stats);
				await RefreshCharacterSelectIdentityAsync(session);
				NotifyRandomPresents(session, result.Presents);
				Log.Ok("character", "[{0}] resetou stats del char={1}; cash={2} lp={3} power={4} pagamento={5}", session.Slot, session.ActiveCharId, result.Cash, result.LevelPoint, result.PowerLevelPoint, payment.UsesCoupon ? "coupon" : "cash");
				return result;
			}
			finally
			{
				gate.Release();
			}
		}
	}

	public async Task<CharacterRenameResult> RenameCharacterAsync(ClientSession session, string newName, byte paymentType, ushort paymentValue)
	{
		CharacterPayment payment = BuildCharacterPayment(session, paymentType, paymentValue);
		if (session.GameInfoId <= 0 || session.ActiveCharId <= 0 || payment == null || !LegacyIdentity.IsValidCharacterName(newName) || GmNameTag.IsTagged(newName))
		{
			return new CharacterRenameResult(CharacterRenameStatus.Failed);
		}
		await _characterNameLock.WaitAsync();
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		checked
		{
			try
			{
				CharacterRenameResult result = await _db.RenameCharacterAsync(session.GameInfoId, session.UserId, session.ActiveCharId, newName, payment);
				if (result.Status != 0)
				{
					return result;
				}
				if (payment.UsesCoupon)
				{
					session.ClearBoxCell((byte)payment.Slot);
				}
				session.Cash = (uint)result.Cash;
				session.CharName = newName;
				await RefreshCharacterSelectIdentityAsync(session);
				NotifyRandomPresents(session, result.Presents);
				Log.Ok("character", "[{0}] renomeou char={1} para '{2}'; cash={3} pagamento={4}", session.Slot, session.ActiveCharId, newName, result.Cash, payment.UsesCoupon ? "coupon" : "cash");
				return result;
			}
			finally
			{
				gate.Release();
				_characterNameLock.Release();
			}
		}
	}

	public async Task<CharacterRenameStatus> RenameCharacter925Async(ClientSession session, byte cell, string newName)
	{
		if (session.GameInfoId <= 0 || session.ActiveCharId <= 0 || CellItem(session, cell) != 10005 || !LegacyIdentity.IsValidCharacterName(newName) || GmNameTag.IsTagged(newName))
		{
			return CharacterRenameStatus.Failed;
		}
		await _characterNameLock.WaitAsync();
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			CharacterRenameStatus status = await _db.RenameCharacterWithItemAsync(session.GameInfoId, session.ActiveCharId, StorageCell(session, cell, 10005), newName);
			if (status != 0)
			{
				return status;
			}
			string old = session.CharName;
			session.CharName = newName;
			await RefreshCharacterSelectIdentityAsync(session);
			Log.Ok("character", "[{0}] ChangingName char={1} '{2}' -> '{3}'", session.Slot, session.ActiveCharId, old, newName);
			return status;
		}
		finally
		{
			gate.Release();
			_characterNameLock.Release();
		}
	}

	private static CharacterPayment? BuildCharacterPayment(ClientSession session, byte paymentType, ushort paymentValue)
	{
		switch (paymentType)
		{
		case 0:
			if (paymentValue != 0)
			{
				return null;
			}
			return new CharacterPayment(0, 0);
		default:
			return null;
		case 1:
			if (paymentValue >= session.BoxItems.Count)
			{
				return new CharacterPayment(1, paymentValue);
			}
			return new CharacterPayment(1, paymentValue, session.BoxRowId[paymentValue], session.BoxItems[paymentValue]);
		}
	}

	private ChatModerationEngine BuildChatModeration()
	{
		WorldConfig.ChatConfig chat = _cfg.Chat;
		ChatModerationSettings settings = new ChatModerationSettings(chat.Enabled, chat.Burst, TimeSpan.FromSeconds(chat.WindowSeconds), chat.RepeatLimit, TimeSpan.FromSeconds(chat.RepeatWindowSeconds), TimeSpan.FromSeconds(chat.AutoMuteSeconds));
		IReadOnlyList<ChatAbuseRule> readOnlyList = ChatModerationEngine.LoadRules(chat.AbuseFile);
		if (chat.Enabled && readOnlyList.Count == 0)
		{
			Log.Warn("chat", "moderación activa sin reglas en '{0}'", chat.AbuseFile);
		}
		else if (chat.Enabled)
		{
			Log.Ok("chat", "moderación activa con {0} regla(s)", readOnlyList.Count);
		}
		return new ChatModerationEngine(settings, readOnlyList);
	}

	public bool ModerateChat(ClientSession sender, ClientSession? recipient, ChatScope scope, string text, out string moderated)
	{
		if (_cfg.Chat.Enabled && recipient != null && recipient.ChatState.BlockedAccounts.Contains(sender.UserId))
		{
			ChatModerationDecision decision = new ChatModerationDecision(ChatModerationAction.Blocked, text, "recipient-block");
			RecordChatDecision(sender, recipient, scope, decision, text.Length);
			moderated = text;
			return false;
		}
		ChatModerationDecision chatModerationDecision = _chatModeration.Evaluate(sender.ChatState, scope, text, DateTime.UtcNow, Environment.TickCount64);
		moderated = chatModerationDecision.Text;
		if (chatModerationDecision.Action != 0)
		{
			RecordChatDecision(sender, recipient, scope, chatModerationDecision, text.Length);
		}
		return chatModerationDecision.Allowed;
	}

	public void MuteForUnauthorizedNotice(ClientSession session)
	{
		DateTime dateTime = DateTime.UtcNow + UnauthorizedNoticeMute;
		if (dateTime > session.ChatState.MutedUntilUtc)
		{
			session.ChatState.Mute(dateTime);
		}
		_db.SaveAutomaticMuteAsync(session.UserId, dateTime, "aviso sin permiso");
		WhisperSystem(session, "No tienes permiso para enviar avisos. Quedas silenciado 1 minuto en el chat.");
		Log.Warn("gm", "[{0}] '{1}' intentó enviar un aviso sin permiso (Authority {2}): silenciado 1 minuto", session.Slot, session.CharName, session.Authority);
	}

	private void RecordChatDecision(ClientSession sender, ClientSession? recipient, ChatScope scope, ChatModerationDecision decision, int originalLength)
	{
		if (decision.AutoMuteUntil.HasValue)
		{
			_db.SaveAutomaticMuteAsync(sender.UserId, decision.AutoMuteUntil.Value, decision.Rule);
		}
		_db.AuditChatDecisionAsync(sender.UserId, recipient?.UserId ?? "", scope, decision, originalLength);
		Log.Warn("chat", "sender='{0}' target='{1}' scope={2} action={3} rule='{4}'", sender.UserId, recipient?.UserId ?? "", scope, decision.Action, decision.Rule);
	}

	internal byte[] FieldStatusFrame(Field field)
	{
		byte[] array = field.Build0x48();
		ChristmasSpawn? christmasSpawn = RollChristmasSpawn(field);
		byte[] array2;
		if (christmasSpawn.HasValue)
		{
			ChristmasSpawn valueOrDefault = christmasSpawn.GetValueOrDefault();
			array2 = ChristmasEventFrames925.FieldStatus(array, valueOrDefault);
		}
		else
		{
			array2 = array;
		}
		byte[] frame = array2;
		return WithZombieFieldStatus(field, frame, joinedInProgress: false);
	}

	private static byte[] WithZombieFieldStatus(Field field, byte[] frame, bool joinedInProgress)
	{
		if (field.Mode != 9)
		{
			return frame;
		}
		return ZombieFrames925.FieldStatus(frame, field.HostZombieSeat, joinedInProgress);
	}

	internal static byte[]? StatusResendFrame(Field field, ClientSession session)
	{
		byte[] array = field.Build0x48();
		ChristmasSpawn spawn;
		byte[] array2 = field.ChristmasResendFor(session.FieldSeat, field.Master == session, out spawn) switch
		{
			ChristmasResend.WithCreature => ChristmasEventFrames925.FieldStatus(array, spawn), 
			ChristmasResend.Skip => null, 
			_ => array, 
		};
		if (array2 != null)
		{
			return WithZombieFieldStatus(field, array2, field.RecAt(session.FieldSeat)?.JoinedInProgress ?? false);
		}
		return null;
	}

	internal byte[] NewRoundFrame(Field field)
	{
		byte[] array = field.Build0x49();
		ChristmasSpawn? christmasSpawn = RollChristmasSpawn(field);
		byte[] array2;
		if (christmasSpawn.HasValue)
		{
			ChristmasSpawn valueOrDefault = christmasSpawn.GetValueOrDefault();
			array2 = ChristmasEventFrames925.NewRound(array, valueOrDefault);
		}
		else
		{
			array2 = array;
		}
		byte[] array3 = array2;
		if (field.Mode != 9)
		{
			return array3;
		}
		return ZombieFrames925.NewRound(array3, field.HostZombieSeat);
	}

	private ChristmasSpawn? RollChristmasSpawn(Field field)
	{
		RoundCreatureEventConfig roundCreatureEvent = RoundCreatureEvent;
		bool flag = roundCreatureEvent?.Active ?? false;
		ChristmasEventConfig christmasEventConfig = (flag ? null : ChristmasEvent);
		ChristmasSpawn? christmasSpawn = (flag ? RoundCreatureRules.Spawn(roundCreatureEvent, field.Mode, RCashBagRules.SecureUnit) : ((christmasEventConfig == null) ? null : ChristmasEventRules.Spawn(christmasEventConfig, field.Mode, RCashBagRules.SecureUnit)));
		field.SetChristmasCreature(christmasSpawn, flag ? roundCreatureEvent.Gifts : christmasEventConfig?.Gifts);
		if (christmasSpawn.HasValue)
		{
			ChristmasSpawn valueOrDefault = christmasSpawn.GetValueOrDefault();
			Log.Info("event", "field={0} ronda {1}: criatura {2} en el marcador {3} ({4})", field.Id, field.Round, valueOrDefault.CreatureWord - 8000, valueOrDefault.Marker, flag ? roundCreatureEvent.Name : "temporada");
		}
		return christmasSpawn;
	}

	internal void OnChristmasCreatureKilled(ClientSession session, ChristmasKillReport report)
	{
		Field field = GetField(session.FieldId);
		if (field != null)
		{
			ChristmasBoxDrop? christmasBoxDrop = field.KillChristmasCreature(session.FieldSeat, report.X, report.Y, report.Z);
			if (christmasBoxDrop.HasValue)
			{
				ChristmasBoxDrop valueOrDefault = christmasBoxDrop.GetValueOrDefault();
				field.BroadcastFieldPlaying(237, ChristmasEventFrames925.BoxPayload(valueOrDefault));
				Log.Info("event", "field={0} la criatura cayó (asiento {1}); caja en ({2:F1}, {3:F1}, {4:F1})", field.Id, valueOrDefault.Seat, valueOrDefault.X, valueOrDefault.Y, valueOrDefault.Z);
			}
		}
	}

	public async Task ClaimChristmasBoxAsync(ClientSession session)
	{
		ClientSession session2 = session;
		Field field = GetField(session2.FieldId);
		if (field != null && session2.GameInfoId > 0)
		{
			ChristmasGift gift = ChristmasEventRules.RollGift(field.ChristmasGifts, RCashBagRules.SecureUnit);
			if ((object)gift != null && field.ClaimChristmasBox() && await UnderCharacterLockAsync(session2, () => _db.PostChristmasGiftAsync(session2.GameInfoId, gift.ItemId)))
			{
				field.BroadcastFieldPlaying(238, ChristmasEventFrames925.NoticePayload(session2.FieldSeat, (ushort)gift.ItemId, 1));
				Log.Ok("event", "[{0}] abrió la caja de regalo: objeto {1} al correo", session2.Slot, gift.ItemId);
			}
		}
	}

	private IEnumerable<ClientSession> OnlineClanMembers(int clanId, int exceptUserId = 0)
	{
		return _sessions.Values.Where((ClientSession s) => clanId > 0 && s.ClanId == clanId && s.GameInfoId != exceptUserId);
	}

	private ClientSession? OnlineAccount(int userId)
	{
		return _sessions.Values.FirstOrDefault((ClientSession s) => userId > 0 && s.GameInfoId == userId);
	}

	private void BroadcastClan(int clanId, byte[] frame, int exceptUserId = 0)
	{
		foreach (ClientSession item in OnlineClanMembers(clanId, exceptUserId))
		{
			item.SendEncryptedFrame(frame);
		}
	}

	private async Task<(IReadOnlyList<ClanMember> Roster, ClanMember? Self)> LoadRosterAsync(ClientSession session)
	{
		ClientSession session2 = session;
		IReadOnlyList<ClanMember> obj = (await _db.LoadClanRosterAsync(session2.ClanId)) ?? Array.Empty<ClanMember>();
		return (Roster: obj, Self: obj.FirstOrDefault((ClanMember member) => member.UserId == session2.GameInfoId));
	}

	public async Task<List<byte[]>> OpenClanPageAsync(ClientSession session)
	{
		List<byte[]> frames = new List<byte[]>();
		ClanSheet clanSheet = ((session.ClanId <= 0) ? null : (await _db.LoadClanSheetAsync(session.ClanId)));
		ClanSheet clanSheet2 = clanSheet;
		if (clanSheet2 != null)
		{
			frames.Add(ClanFrames.Sheet(clanSheet2));
			frames.Add(ClanFrames.Text(intro: false, clanSheet2.Notice));
			frames.Add(ClanFrames.Text(intro: true, clanSheet2.Intro));
			List<byte[]> list = frames;
			list.Add(ClanFrames.Activity(await _db.LoadClanActivityAsync(clanSheet2.Id)));
		}
		frames.Add(ClanFrames.PageReady());
		return frames;
	}

	public async Task<byte[]> ClanMembersFrameAsync(ClientSession session)
	{
		ClientSession session2 = session;
		if (session2.ClanId <= 0)
		{
			return ClanFrames.MembersStatus(1);
		}
		IReadOnlyList<ClanMember> readOnlyList = await _db.LoadClanRosterAsync(session2.ClanId);
		if (readOnlyList == null)
		{
			return ClanFrames.MembersStatus(2);
		}
		List<ClanMember> list = readOnlyList.Where((ClanMember member) => member.UserId != session2.GameInfoId).ToList();
		return (list.Count == 0) ? ClanFrames.MembersStatus(1) : ClanFrames.Members(list);
	}

	public async Task<byte[]> CheckClanNameAsync(ClientSession session, string name, byte cell)
	{
		if (session.ClanId != 0 || !ClanRules.IsValidName(name) || !BoxCellHolds(session, cell, 10112))
		{
			return ClanFrames.NameCheck(1, name, cell);
		}
		return ClanFrames.NameCheck((byte)((await _db.ClanNameExistsAsync(name)) ? 2 : 0), name, cell);
	}

	public async Task<List<byte[]>> CreateClanAsync(ClientSession session, string name, ClanEmblem emblem, byte cell)
	{
		ClientSession session2 = session;
		string name2 = name;
		if (session2.ClanId != 0 || !ClanRules.IsValidName(name2) || !BoxCellHolds(session2, cell, 10112))
		{
			return new List<byte[]> { ClanFrames.Created(1, name2, emblem, cell) };
		}
		int? num = await UnderCharacterLockAsync(session2, () => _db.CreateClanAsync(session2.GameInfoId, name2, emblem, new StorageItem(session2.BoxRowId[cell], 10112, 0, cell, 0, 0, Posted: false, 0, 0L)));
		if (!num.HasValue || num.GetValueOrDefault() <= 0)
		{
			return new List<byte[]> { ClanFrames.Created((byte)((!num.HasValue) ? 1 : 2), name2, emblem, cell) };
		}
		session2.ClearBoxCell(cell);
		session2.ClanId = num.Value;
		session2.ClanGrade = 4;
		session2.SetClanBadge(name2, emblem);
		RecordAchievement(session2, AchievementCounterKey.Of(18), 1L);
		List<byte[]> frames = new List<byte[]> { ClanFrames.Created(0, name2, emblem, cell) };
		ClanSheet clanSheet = await _db.LoadClanSheetAsync(num.Value);
		if ((object)clanSheet != null)
		{
			frames.Add(ClanFrames.Sheet(clanSheet));
		}
		return frames;
	}

	public async Task<byte[]> UpdateClanAsync(ClientSession session, byte cell, string? newName, ClanEmblem? emblem)
	{
		string newName2 = newName;
		ClientSession session2 = session;
		int item = ((newName2 != null) ? 10113 : 10114);
		if (session2.ClanId <= 0 || session2.ClanGrade != 4 || !BoxCellHolds(session2, cell, item) || (newName2 != null && !ClanRules.IsValidName(newName2)) || (emblem.HasValue && emblem.GetValueOrDefault().IsEmpty))
		{
			return Fail(1);
		}
		ClanSheet before = await _db.LoadClanSheetAsync(session2.ClanId);
		bool? flag = await UnderCharacterLockAsync(session2, () => _db.UpdateClanByMasterAsync(session2.GameInfoId, session2.ClanId, new StorageItem(session2.BoxRowId[cell], item, 0, cell, 0, 0, Posted: false, 0, 0L), newName2, emblem));
		if (!flag.GetValueOrDefault())
		{
			return Fail((byte)((!flag.HasValue) ? 1 : 2));
		}
		session2.ClearBoxCell(cell);
		foreach (ClientSession item2 in OnlineClanMembers(session2.ClanId).Append(session2).Distinct())
		{
			item2.SetClanBadge(newName2 ?? item2.ClanName, emblem ?? item2.ClanEmblem);
		}
		if (newName2 != null)
		{
			BroadcastClan(session2.ClanId, ClanFrames.RenameNotice(newName2, before?.Name ?? ""), session2.GameInfoId);
			return ClanFrames.Renamed(0, newName2, cell);
		}
		BroadcastClan(session2.ClanId, ClanFrames.EmblemNotice(emblem.Value), session2.GameInfoId);
		return ClanFrames.EmblemChanged(0, emblem.Value, cell);
		byte[] Fail(byte status)
		{
			if (newName2 == null)
			{
				return ClanFrames.EmblemChanged(status, emblem.GetValueOrDefault(), cell);
			}
			return ClanFrames.Renamed(status, newName2, cell);
		}
	}

	public async Task<byte[]> LeaveClanAsync(ClientSession session)
	{
		if (session.ClanId <= 0)
		{
			return ClanFrames.Left(1);
		}
		ClanMember self = (await LoadRosterAsync(session)).Item2;
		if (self == null)
		{
			return ClanFrames.Left(1);
		}
		int clanId = session.ClanId;
		bool disband = self.Grade == 4;
		if (!(await _db.LeaveClanAsync(session.GameInfoId, clanId, disband)))
		{
			return ClanFrames.Left(1);
		}
		if (disband)
		{
			foreach (ClientSession item in OnlineClanMembers(clanId, session.GameInfoId).ToList())
			{
				item.SendEncryptedFrame(ClanFrames.MemberNotice(272, self.Name));
				item.ClanId = 0;
				item.ClanGrade = 0;
				item.SetClanBadge("", default(ClanEmblem));
			}
		}
		else
		{
			await _db.RecordClanActivityAsync(clanId, self.Name, 7);
			BroadcastClan(clanId, ClanFrames.MemberNotice(271, self.Name), session.GameInfoId);
		}
		Log.Ok("clan", "clan {0}: user={1} {2}", clanId, session.GameInfoId, disband ? "lo disolvió" : "salió");
		session.ClanId = 0;
		session.ClanGrade = 0;
		session.SetClanBadge("", default(ClanEmblem));
		return ClanFrames.Left(0);
	}

	public async Task<byte[]> SetClanMemberAsync(ClientSession session, string name, byte? grade)
	{
		string name2 = name;
		if (session.ClanId <= 0)
		{
			return Fail();
		}
		(IReadOnlyList<ClanMember>, ClanMember) tuple = await LoadRosterAsync(session);
		IReadOnlyList<ClanMember> roster = tuple.Item1;
		ClanMember self = tuple.Item2;
		int targetId = await _db.FindAccountByCharacterNameAsync(name2);
		ClanMember target = roster.FirstOrDefault((ClanMember member) => member.UserId == targetId);
		if (self == null || target == null)
		{
			return Fail();
		}
		bool self2 = target.UserId == self.UserId;
		int submasters = roster.Count((ClanMember member) => member.Grade == 3);
		bool flag = !((!grade.HasValue) ? ClanRules.CanKick(self.Grade, target.Grade, self2) : ClanRules.CanSetGrade(self.Grade, target.Grade, grade.Value, self2, submasters));
		if (!flag)
		{
			flag = !(await _db.SetMemberGradeAsync(session.ClanId, self.UserId, target.UserId, grade.GetValueOrDefault()));
		}
		if (flag)
		{
			return Fail();
		}
		int clanId = session.ClanId;
		ClientSession online = OnlineAccount(target.UserId);
		if (!grade.HasValue)
		{
			await _db.RecordClanActivityAsync(clanId, target.Name, 3);
			BroadcastClan(clanId, ClanFrames.MemberNotice(273, target.Name), self.UserId);
			if (online != null)
			{
				online.ClanId = 0;
				online.ClanGrade = 0;
				online.SetClanBadge("", default(ClanEmblem));
			}
			return ClanFrames.Kicked(0, target.Name);
		}
		byte newGrade = grade.Value;
		WorldDatabase db = _db;
		int clanId2 = clanId;
		string name3 = target.Name;
		await db.RecordClanActivityAsync(clanId2, name3, newGrade switch
		{
			4 => 4, 
			3 => 5, 
			_ => 6, 
		});
		BroadcastClan(clanId, ClanFrames.GradeNotice(target.Name, newGrade), self.UserId);
		if (online != null)
		{
			online.ClanGrade = newGrade;
		}
		if (newGrade == 4)
		{
			session.ClanGrade = 2;
		}
		return ClanFrames.GradeSet(0, target.Name, newGrade);
		byte[] Fail()
		{
			if (grade.HasValue)
			{
				return ClanFrames.GradeSet(1, name2, grade.Value);
			}
			return ClanFrames.Kicked(1, name2);
		}
	}

	public async Task<byte[]> ClanRequestsFrameAsync(ClientSession session)
	{
		if (session.ClanId <= 0 || !ClanRules.CanManage(session.ClanGrade))
		{
			return ClanFrames.Requests(1, Array.Empty<ClanApplicant>());
		}
		IReadOnlyList<ClanApplicant> readOnlyList = await _db.LoadClanRequestsAsync(session.ClanId);
		return (readOnlyList == null) ? ClanFrames.Requests(1, Array.Empty<ClanApplicant>()) : ClanFrames.Requests(0, readOnlyList);
	}

	public async Task<byte[]> DecideClanRequestAsync(ClientSession session, string name, bool reject)
	{
		if (session.ClanId <= 0 || session.ClanGrade != 4)
		{
			return ClanFrames.RequestDecided(3, name);
		}
		int applicantId = await _db.FindAccountByCharacterNameAsync(name);
		IReadOnlyList<ClanApplicant> source = (await _db.LoadClanRequestsAsync(session.ClanId)) ?? Array.Empty<ClanApplicant>();
		ClanApplicant applicant = source.FirstOrDefault((ClanApplicant request) => request.UserId == applicantId);
		if (applicant == null)
		{
			return ClanFrames.RequestDecided(2, name);
		}
		if (!(await _db.DecideClanRequestAsync(session.ClanId, applicant.UserId, !reject, _cfg.Clan.MaxMembers)))
		{
			return ClanFrames.RequestDecided(3, name);
		}
		int clanId = session.ClanId;
		ClanSheet sheet = await _db.LoadClanSheetAsync(clanId);
		string clanName = sheet?.Name ?? "";
		ClientSession online = OnlineAccount(applicant.UserId);
		if (reject)
		{
			await _db.RecordClanActivityAsync(clanId, applicant.Name, 2);
			online?.SendEncryptedFrame(ClanFrames.RejectedNotice(applicant.Name, clanName));
			return ClanFrames.RequestDecided(1, applicant.Name);
		}
		await _db.RecordClanActivityAsync(clanId, applicant.Name, 1);
		if (online != null)
		{
			online.ClanId = clanId;
			online.ClanGrade = 2;
			online.SetClanBadge(clanName, sheet?.Emblem ?? default(ClanEmblem));
			if (sheet != null)
			{
				online.SendEncryptedFrame(ClanFrames.Sheet(sheet));
			}
		}
		BroadcastClan(clanId, ClanFrames.JoinedNotice(applicant.Name, clanName), session.GameInfoId);
		Log.Ok("clan", "clan {0}: user={1} ('{2}') aprobado", clanId, applicant.UserId, applicant.Name);
		return ClanFrames.RequestDecided(0, applicant.Name);
	}

	public async Task<byte[]> SetClanTextAsync(ClientSession session, bool intro, string text)
	{
		bool flag = session.ClanId <= 0 || !ClanRules.CanManage(session.ClanGrade);
		if (!flag)
		{
			flag = !(await _db.SetClanTextAsync(session.ClanId, intro, text));
		}
		if (flag)
		{
			return ClanFrames.TextSaved(intro, 1);
		}
		BroadcastClan(session.ClanId, ClanFrames.Text(intro, text));
		return ClanFrames.TextSaved(intro, 0);
	}

	public async Task<byte[]> ClanRankingFrameAsync(uint first)
	{
		IReadOnlyList<ClanRankEntry> readOnlyList = await _db.LoadClanRankingAsync(first);
		return (readOnlyList == null) ? ClanFrames.Ranking(1, Array.Empty<ClanRankEntry>()) : ClanFrames.Ranking(0, readOnlyList);
	}

	public async Task<byte[]> SearchClanFrameAsync(string name)
	{
		ClanSheet clanSheet = ((!ClanRules.IsValidName(name)) ? null : (await _db.FindClanSheetAsync(name)));
		ClanSheet clanSheet2 = clanSheet;
		return ClanFrames.SearchResult((clanSheet2 == null) ? ((byte)1) : ((byte)0), clanSheet2);
	}

	public async Task<byte[]> ApplyToClanAsync(ClientSession session, string clanName, bool replace)
	{
		if (session.ClanId != 0)
		{
			return ClanFrames.Applied(4);
		}
		return ClanFrames.Applied(await _db.ApplyToClanAsync(session.GameInfoId, clanName, replace));
	}

	public void AnnounceClanWar(Field field, ClientSession master)
	{
		if (!field.IsClanWar || master.ClanId <= 0 || master.ClanName.Length == 0)
		{
			return;
		}
		byte[] plaintext = ClanFrames.WarCreated(ClanWarWorldIndex, (ushort)field.Id, master.ClanName);
		foreach (ClientSession value in _sessions.Values)
		{
			if (value.ActiveCharId > 0)
			{
				value.SendEncryptedFrame(plaintext);
			}
		}
		Log.Ok("clan", "[{0}] guerra de clanes: sala {1} del clan '{2}'", master.Slot, field.Id, master.ClanName);
	}

	private static ClanWarCapture? CaptureClanWar(Field field, byte winner)
	{
		if (!field.IsClanWar || field.Mode == 0)
		{
			return null;
		}
		int num = field.TeamClan(0);
		int num2 = field.TeamClan(1);
		if (!ClanWarRules.IsSettleable(num, num2))
		{
			return null;
		}
		List<int>[] array = new List<int>[2]
		{
			new List<int>(),
			new List<int>()
		};
		string[] array2 = new string[2] { "", "" };
		PlayerRec[] slots = field.Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (!playerRec.Participant)
			{
				continue;
			}
			ClientSession session = playerRec.Session;
			if (session != null)
			{
				int team = playerRec.Team;
				if (session.ClanId != ((team == 0) ? num : num2))
				{
					return null;
				}
				if (session.GameInfoId > 0)
				{
					array[team].Add(session.GameInfoId);
				}
				if (array2[team].Length == 0)
				{
					array2[team] = session.ClanName;
				}
			}
		}
		return new ClanWarCapture(winner, num, array2[0], array[0].ToArray(), num2, array2[1], array[1].ToArray());
	}

	private ClanWarSide ClanWarSideOf(int clanId, byte team, byte winner, int[] users)
	{
		(int Win, int Lose, int Draw) tuple = MatchOutcome(team, winner);
		int item = tuple.Win;
		int item2 = tuple.Lose;
		int item3 = tuple.Draw;
		int exp = ((item != 0) ? _cfg.Clan.WarWinExp : ((item3 != 0) ? _cfg.Clan.WarDrawExp : _cfg.Clan.WarLoseExp));
		return new ClanWarSide(clanId, item, item2, item3, exp, users);
	}

	private async Task<bool> SettleClanWarAsync(Guid matchId, ClanWarCapture war)
	{
		ClanWarTotals clanWarTotals = await _db.SettleClanWarAsync(matchId, new ClanWarSide[2]
		{
			ClanWarSideOf(war.ClanA, 0, war.Winner, war.UsersA),
			ClanWarSideOf(war.ClanB, 1, war.Winner, war.UsersB)
		});
		if (clanWarTotals == null)
		{
			return false;
		}
		if (clanWarTotals.ClanPoints.Count == 0)
		{
			return true;
		}
		if (war.Winner < 2)
		{
			byte[] plaintext = ((war.Winner == 0) ? ClanFrames.WarResult(war.NameA, war.NameB) : ClanFrames.WarResult(war.NameB, war.NameA));
			foreach (ClientSession value in _sessions.Values)
			{
				if (value.ActiveCharId > 0)
				{
					value.SendEncryptedFrame(plaintext);
				}
			}
		}
		foreach (KeyValuePair<int, uint> clanPoint in clanWarTotals.ClanPoints)
		{
			BroadcastClan(clanPoint.Key, ClanFrames.ClanPoints(clanPoint.Value));
		}
		foreach (KeyValuePair<int, uint> memberPoint in clanWarTotals.MemberPoints)
		{
			OnlineAccount(memberPoint.Key)?.SendEncryptedFrame(ClanFrames.MemberPoints(memberPoint.Value));
		}
		Log.Ok("clan", "guerra {0}: '{1}' vs '{2}' -> {3}", matchId.ToString("N"), war.NameA, war.NameB, (war.Winner == 0) ? war.NameA : ((war.Winner == 1) ? war.NameB : "empate"));
		return true;
	}

	public Task<bool> AdvanceAfterStageAsync(ClientSession session, byte stageId)
	{
		if (stageId != 66)
		{
			return Task.FromResult(result: false);
		}
		ClassAdvanceRefusal classAdvanceRefusal = ClassAdvancementRules.Check(new ClassAdvanceCandidate(session.CharClass, session.Advance, session.CharLevel, session.CharWin, ClassAdvancementRules.CountSRanks(session.StageRanks), session.Gold));
		if (classAdvanceRefusal != 0)
		{
			Log.Warn("level", "[{0}] stage de avance superado sin requisito: {1}", session.Slot, classAdvanceRefusal);
			return Task.FromResult(result: false);
		}
		return AdvanceClassAsync(session, 2000u);
	}

	public Task<bool> AdvanceClassByGmAsync(ClientSession session)
	{
		if (!session.IsGm || session.CharClass >= 5 || session.Advance != 0)
		{
			return Task.FromResult(result: false);
		}
		return AdvanceClassAsync(session, 0u);
	}

	private async Task<bool> AdvanceClassAsync(ClientSession session, uint goldCost)
	{
		ClientSession session2 = session;
		if (session2.ActiveCharId <= 0)
		{
			return false;
		}
		ConsumeResult consumeResult = await UnderCharacterLockAsync(session2, () => _db.AdvanceClassAsync(session2.GameInfoId, session2.ActiveCharId, goldCost));
		if (!consumeResult.Success)
		{
			return false;
		}
		session2.Advance = 1;
		session2.CharLevel = 1;
		session2.CharExp = 0L;
		session2.CharLevelPoint = 0u;
		Array.Clear(session2.Stats);
		session2.Gold = consumeResult.Value;
		Log.Ok("level", "[{0}] personaje {1} avanzado (clase {2})", session2.Slot, session2.ActiveCharId, session2.CharClass);
		return true;
	}

	public async Task<bool> UseClassChangeAsync(ClientSession session, ClassChangeRequest request)
	{
		byte cell = request.ConsumableSlot;
		if (session.GameInfoId <= 0 || session.ActiveCharId <= 0 || request.CharacterId != session.ActiveCharId || request.CurrentClass != session.CharClass || !ClassChangeRules.IsValidChange(request.CurrentClass, request.NewClass) || !BoxCellHolds(session, cell, 10082))
		{
			return false;
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			if (!(await _db.ChangeCharacterClassAsync(new ClassChangeCommand(session.GameInfoId, session.ActiveCharId, new StorageItem(session.BoxRowId[cell], 10082, 0, cell, 0, 0, Posted: false, 0, 0L), request.CurrentClass, request.NewClass))).GetValueOrDefault())
			{
				return false;
			}
			session.CharClass = request.NewClass;
			session.ClearBoxCell(cell);
			return true;
		}
		finally
		{
			gate.Release();
		}
	}

	public async Task<ComposeOutcome> ComposeItemAsync(ClientSession session, ComposeRequest request)
	{
		ClientSession session2 = session;
		byte consumable = request.ConsumableSlot;
		byte form = request.FormSlot;
		byte target = request.BaseSlot;
		if (session2.GameInfoId <= 0 || request.ConsumableItemId != 10136 || !DistinctCells(consumable, form, target) || !BoxCellHolds(session2, consumable, request.ConsumableItemId) || !BoxCellHolds(session2, form, request.FormItemId) || !BoxCellHolds(session2, target, request.BaseItemId))
		{
			return ComposeOutcome.Failed(2);
		}
		ItemDef itemDef = FindItemDef(request.BaseItemId);
		ItemDef itemDef2 = FindItemDef(request.FormItemId);
		if (itemDef == null || itemDef2 == null || !ComposeRules.CanCompose(itemDef, itemDef2))
		{
			return ComposeOutcome.Failed(2);
		}
		int? num = await UnderCharacterLockAsync(session2, () => _db.ComposeItemAsync(new ComposeCommand(session2.GameInfoId, new StorageItem(session2.BoxRowId[consumable], request.ConsumableItemId, 0, consumable, 0, 0, Posted: false, 0, 0L), new StorageItem(session2.BoxRowId[form], request.FormItemId, 0, form, 0, 0, Posted: false, 0, 0L), new StorageItem(session2.BoxRowId[target], request.BaseItemId, 0, target, 0, 0, Posted: false, 0, 0L))));
		if (!num.HasValue || num.GetValueOrDefault() <= 0)
		{
			return ComposeOutcome.Failed((byte)((!num.HasValue) ? 1 : 2));
		}
		session2.SetRowAppearance(session2.BoxRowId[target], num.Value);
		session2.ClearBoxCell(consumable);
		session2.ClearBoxCell(form);
		return new ComposeOutcome(0, new byte[2] { consumable, form });
	}

	public async Task<ComposeOutcome> RemoveComposeAsync(ClientSession session, ComposeRemoveRequest request)
	{
		ClientSession session2 = session;
		byte remover = request.RemoverSlot;
		byte target = request.TargetSlot;
		if (session2.GameInfoId <= 0 || !DistinctCells(remover, target) || !BoxCellHolds(session2, remover, 10163) || target >= session2.BoxItems.Count || session2.BoxItems[target] == 0 || session2.BoxRowId[target] <= 0)
		{
			return ComposeOutcome.Failed(3);
		}
		int itemId = session2.BoxItems[target];
		int rowId = session2.BoxRowId[target];
		bool? flag = await UnderCharacterLockAsync(session2, () => _db.RemoveComposeAsync(session2.GameInfoId, new StorageItem(session2.BoxRowId[remover], 10163, 0, remover, 0, 0, Posted: false, 0, 0L), new StorageItem(rowId, itemId, 0, target, 0, 0, Posted: false, 0, 0L)));
		if (!flag.GetValueOrDefault())
		{
			return ComposeOutcome.Failed((byte)((!flag.HasValue) ? 1 : 3));
		}
		session2.SetRowAppearance(rowId, 0);
		session2.ClearBoxCell(remover);
		return new ComposeOutcome(0, new byte[1] { remover });
	}

	public async Task<ComposeOutcome> ExtractItemAsync(ClientSession session, ExtractRequest request)
	{
		ClientSession session2 = session;
		byte consumable = request.ConsumableSlot;
		byte source = request.SourceSlot;
		byte target = request.TargetSlot;
		if (session2.GameInfoId <= 0 || !DistinctCells(consumable, source, target) || !BoxCellHolds(session2, consumable, 10164) || !BoxCellLive(session2, source) || !BoxCellLive(session2, target))
		{
			return ComposeOutcome.Failed(3);
		}
		int sourceItem = session2.BoxItems[source];
		int targetItem = session2.BoxItems[target];
		ItemDef itemDef = FindItemDef(sourceItem);
		ItemDef itemDef2 = FindItemDef(targetItem);
		if (itemDef == null || itemDef2 == null || !ComposeRules.CanExtract(itemDef) || !ComposeRules.CanExtract(itemDef2))
		{
			return ComposeOutcome.Failed(3);
		}
		int? num = await UnderCharacterLockAsync(session2, () => _db.ExtractItemAsync(new ExtractCommand(session2.GameInfoId, new StorageItem(session2.BoxRowId[consumable], 10164, 0, consumable, 0, 0, Posted: false, 0, 0L), new StorageItem(session2.BoxRowId[source], sourceItem, 0, source, 0, 0, Posted: false, 0, 0L), new StorageItem(session2.BoxRowId[target], targetItem, 0, target, 0, 0, Posted: false, 0, 0L))));
		if (!num.HasValue || num.GetValueOrDefault() <= 0)
		{
			return ComposeOutcome.Failed((byte)((!num.HasValue) ? 1 : 3));
		}
		session2.BoxLevel[target] = num.Value;
		session2.BoxLevel[source] = 0;
		session2.ClearBoxCell(consumable);
		return new ComposeOutcome(0, new byte[1] { consumable });
	}

	private async Task<T> UnderCharacterLockAsync<T>(ClientSession session, Func<Task<T>> action)
	{
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			return await action();
		}
		finally
		{
			gate.Release();
		}
	}

	private static bool DistinctCells(params byte[] cells)
	{
		for (int i = 0; i < cells.Length; i++)
		{
			for (int j = 0; j < i; j++)
			{
				if (cells[i] == cells[j])
				{
					return false;
				}
			}
		}
		return true;
	}

	private static bool BoxCellLive(ClientSession session, byte cell)
	{
		if (cell < session.BoxItems.Count && session.BoxItems[cell] != 0)
		{
			return session.BoxRowId[cell] > 0;
		}
		return false;
	}

	public Field? GetField(int id)
	{
		if (id < 0)
		{
			return null;
		}
		lock (Fields)
		{
			return Fields.Find((Field field) => field.Id == id);
		}
	}

	public Room? GetRoom(int id)
	{
		if (id >= 0)
		{
			return Rooms.Find((Room r) => r.Id == id);
		}
		return null;
	}

	public Field CreateField(RoomCreationOptions options, ClientSession master, Action<Field>? configure = null)
	{
		lock (_fieldCreationLock)
		{
			int num;
			lock (Fields)
			{
				num = FindFreeFieldId();
			}
			if (num < 0)
			{
				throw new InvalidOperationException("El World alcanzó el límite de salas.");
			}
			Field field = new Field(num)
			{
				Name = options.Name,
				CreatorCharacterName = master.CharName,
				Password = options.Password,
				Description = options.Description,
				Searchable = options.Searchable,
				Mode = options.Mode,
				MapId = options.MapId,
				MaxPlayers = options.Capacity,
				MaxRounds = options.Rounds,
				RoundDurationSec = options.DurationSeconds,
				FragLimit = options.FragLimit,
				MinLevel = options.MinLevel,
				MaxLevel = options.MaxLevel,
				LevelRangeCode = options.LevelRangeCode,
				State = 1,
				Settled = true
			};
			configure?.Invoke(field);
			field.InitializeLobbySlots();
			if (!JoinField(master, field, asMaster: true))
			{
				throw new InvalidOperationException("No se pudo asignar al anfitrión de la sala.");
			}
			lock (Fields)
			{
				Fields.Add(field);
			}
			Log.Info("field", "[{0}] creó la sala {1} '{2}' (map={3} mode={4} cap={5})", master.Slot, field.Id, options.Name, options.MapId, options.Mode, field.MaxPlayers);
			_botEngine.WarmUpFieldAsync(field, _cts?.Token ?? CancellationToken.None);
			return field;
		}
	}

	private int FindFreeFieldId()
	{
		int num = Math.Clamp(_cfg.MaxField, 1, 65536);
		int id;
		for (id = 1; id < num; id++)
		{
			if (!Fields.Exists((Field field) => field.Id == id))
			{
				return id;
			}
		}
		return -1;
	}

	public bool JoinField(ClientSession session, Field field, bool asMaster)
	{
		if (session.FieldId >= 0 && session.FieldId != field.Id)
		{
			LeaveField(session);
		}
		lock (field.SyncRoot)
		{
			if (field.State != 1 || field.Count >= field.MaxPlayers || (!asMaster && field.IsVotePenalized(session, Environment.TickCount64)))
			{
				return false;
			}
			field.Add(session);
			int num = field.AssignSeat(session);
			if (num < 0)
			{
				field.Remove(session);
				return false;
			}
			session.FieldId = field.Id;
			session.FieldSeat = (byte)num;
			session.FieldObjectIndex = (ushort)num;
			field.Slots[num].UsesTunneling = _cfg.ForceTunneling || session.UdpObservedEndpoint == null;
			session.InField = true;
			session.FieldSecondary = true;
			session.SecondActive = true;
			session.Status = 2;
			if (asMaster)
			{
				field.Master = session;
				field.MasterSlot = num;
			}
			Log.Info("room", "[{0}] entrou na sala {1} seat={2} master={3}", session.Slot, field.Id, num, asMaster);
			return true;
		}
	}

	public bool JoinFieldAsObserver(ClientSession session, Field field)
	{
		if (session.FieldId >= 0 && session.FieldId != field.Id)
		{
			LeaveField(session);
		}
		lock (field.SyncRoot)
		{
			if (field.State == 0)
			{
				return false;
			}
			field.Add(session);
			int num = field.AssignObserverSeat(session);
			if (num < 0)
			{
				field.Remove(session);
				return false;
			}
			session.FieldId = field.Id;
			session.FieldSeat = (byte)num;
			session.FieldObjectIndex = (ushort)num;
			session.FieldObserver = true;
			field.Slots[num].UsesTunneling = _cfg.ForceTunneling || session.UdpObservedEndpoint == null;
			session.InField = true;
			session.FieldSecondary = true;
			session.SecondActive = true;
			session.Status = 2;
			Log.Info("room", "[{0}] GM observador en la sala {1} seat={2} (estado {3})", session.Slot, field.Id, num, field.State);
			return true;
		}
	}

	public RoomJoinStatus TryJoinRoom(ClientSession session, Field field, string password)
	{
		lock (field.SyncRoot)
		{
			if (field.State == 0)
			{
				return RoomJoinStatus.Unavailable;
			}
			if (session.IsGm && session.GmObserverMode && !field.IsLadder && !session.IsLadder)
			{
				return (!JoinFieldAsObserver(session, field)) ? RoomJoinStatus.Full : RoomJoinStatus.Success;
			}
			if (field.IsLadder || session.IsLadder)
			{
				return RoomJoinStatus.Unavailable;
			}
			if (field.State == 2)
			{
				return field.IsClanWar ? RoomJoinStatus.ClanWarStarted : RoomJoinStatus.InGame;
			}
			if (field.IsClanWar)
			{
				RoomJoinStatus roomJoinStatus = field.ClanWarJoinStatus(session);
				if (roomJoinStatus != 0)
				{
					return roomJoinStatus;
				}
			}
			if (session.CharLevel < field.MinLevel || session.CharLevel > field.MaxLevel)
			{
				return RoomJoinStatus.Ineligible;
			}
			if (field.IsVotePenalized(session, Environment.TickCount64))
			{
				return RoomJoinStatus.VotePenalty;
			}
			if (field.Count >= field.MaxPlayers)
			{
				return RoomJoinStatus.Full;
			}
			if (!string.Equals(field.Password, password, StringComparison.Ordinal))
			{
				return RoomJoinStatus.InvalidPassword;
			}
			return (!JoinField(session, field, asMaster: false)) ? RoomJoinStatus.Full : RoomJoinStatus.Success;
		}
	}

	public RoomListSnapshot[] ListJoinableFields(int startId, int maxCount)
	{
		Field[] source;
		lock (Fields)
		{
			source = Fields.ToArray();
		}
		return (from field in source
			where field.Searchable
			select field.CaptureRoomListSnapshot() into field
			where field.FieldId >= startId && !field.InGame
			select field).Take(Math.Clamp(maxCount, 0, 10)).ToArray();
	}

	public RoomListSnapshot[] ListJoinableFields(ClientSession session, RoomListQuery query)
	{
		ClientSession session2 = session;
		Field[] source;
		lock (Fields)
		{
			source = Fields.ToArray();
		}
		RoomListSnapshot[] array = (from field in source
			where field.Searchable
			select field.CaptureRoomListSnapshot() into field
			where query.Includes(field, session2.CharLevel)
			orderby field.FieldId
			select field).ToArray();
		IEnumerable<RoomListSnapshot> source2;
		if (!query.Forward)
		{
			IEnumerable<RoomListSnapshot> enumerable = from field in array
				where field.FieldId < query.Cursor
				orderby field.FieldId descending
				select field;
			source2 = enumerable;
		}
		else
		{
			source2 = array.Where((RoomListSnapshot field) => field.FieldId > query.Cursor);
		}
		RoomListSnapshot[] array2 = source2.Take(query.MaxCount).ToArray();
		if (array2.Length != 0 || query.Cursor == 0 || array.Length == 0)
		{
			return array2;
		}
		if (!query.Forward)
		{
			return array.Take(query.MaxCount).ToArray();
		}
		return array.TakeLast(query.MaxCount).ToArray();
	}

	public bool TryQuickJoinField(ClientSession session, out Field? joinedField)
	{
		Field[] array;
		lock (Fields)
		{
			array = Fields.ToArray();
		}
		Field[] array2 = array;
		foreach (Field field in array2)
		{
			lock (field.SyncRoot)
			{
				if (!field.Searchable || field.Mode == 0 || field.Master == session || TryJoinRoom(session, field, "") != 0)
				{
					continue;
				}
				joinedField = field;
				return true;
			}
		}
		joinedField = null;
		return false;
	}

	public Field EnsureFieldForSession(ClientSession s)
	{
		Field field = GetField(s.FieldId) ?? CreateField(new RoomCreationOptions
		{
			Name = ((s.CharName.Length > 0) ? s.CharName : $"field{s.Slot}"),
			CapacityOverride = (byte)8
		}, s);
		lock (field.SyncRoot)
		{
			field.State = 2;
			int num = field.AssignSeat(s);
			if (num >= 0)
			{
				s.FieldSeat = (byte)num;
				s.FieldObjectIndex = (ushort)num;
			}
			if (field.MasterSlot < 0 || field.MasterSlot >= 20)
			{
				field.MasterSlot = num;
			}
		}
		return field;
	}

	public void LeaveField(ClientSession s)
	{
		Field field = GetField(s.FieldId);
		if (field == null)
		{
			return;
		}
		lock (field.SyncRoot)
		{
			RemoveFieldMember(field, s);
		}
	}

	public bool TryKickFieldMember(ClientSession requester, byte targetSeat, out ClientSession? victim)
	{
		victim = null;
		Field field = GetField(requester.FieldId);
		if (field == null)
		{
			return false;
		}
		lock (field.SyncRoot)
		{
			if (field.Master != requester)
			{
				return false;
			}
			PlayerRec playerRec = field.RecAt(targetSeat);
			if (playerRec?.Session == null || playerRec.Session == requester || !playerRec.Participant)
			{
				return false;
			}
			victim = playerRec.Session;
			RemoveFieldMember(field, victim);
			return true;
		}
	}

	public bool TryRemoveFieldMember(ClientSession requester, byte targetSeat, out ClientSession? victim, out bool unauthorized)
	{
		victim = null;
		unauthorized = false;
		Field field = GetField(requester.FieldId);
		if (field == null)
		{
			return false;
		}
		lock (field.SyncRoot)
		{
			PlayerRec playerRec = field.FindRec(requester);
			if (playerRec == null)
			{
				return false;
			}
			if (requester.SubStatus != 52 && requester.SubStatus != 1 && playerRec.Slot != field.MasterSlot)
			{
				unauthorized = true;
				return false;
			}
			PlayerRec playerRec2 = field.RecAt(targetSeat);
			if (playerRec2?.Session == null || !playerRec2.Occupied || playerRec2.Session.SubStatus == 1)
			{
				return false;
			}
			victim = playerRec2.Session;
			RemoveFieldMember(field, victim);
			return true;
		}
	}

	private void RemoveFieldMember(Field field, ClientSession session)
	{
		if (field.State == 1 && !field.Settled)
		{
			SettleMatchAsync(field);
		}
		NoteLadderDeparture(field, session);
		byte fieldSeat = session.FieldSeat;
		bool flag = field.Master == session;
		PlayerRec playerRec = field.FindRec(session);
		bool flag2 = playerRec != null && playerRec.Observer && playerRec.ObserverSeatWasClosed;
		FieldVoteFinal fieldVoteFinal = field.CancelVoteForDeparture(fieldSeat);
		if (fieldVoteFinal != null)
		{
			field.BroadcastFieldPlaying(95, FieldVoteFrames.ResultBody(fieldVoteFinal), session);
		}
		bool flag3 = field.ApplyPlayerDeparture(fieldSeat);
		bool flag4 = field.UnregisterTunnelingPresence(fieldSeat) == TunnelingPresenceChange.Disabled;
		field.Remove(session);
		ClearFieldState(session);
		if (field.Count == 0)
		{
			ClientSession[] array = field.Players.ToArray();
			foreach (ClientSession clientSession in array)
			{
				field.Remove(clientSession);
				ClearFieldState(clientSession);
				try
				{
					clientSession.SendRoomListState();
				}
				catch
				{
				}
			}
			Bots.RemoveAllBots(field);
			lock (Fields)
			{
				Fields.Remove(field);
			}
			StopNativeBots(field.Id);
			Log.Info("field", "field {0} '{1}' liberado (vacío)", field.Id, field.Name);
			return;
		}
		field.BroadcastField(58, new byte[1] { fieldSeat });
		if (flag2)
		{
			field.BroadcastField(66, new byte[2] { fieldSeat, 0 });
		}
		if (flag4)
		{
			field.BroadcastField(85, Array.Empty<byte>());
		}
		if (flag3)
		{
			field.BroadcastFieldPlaying(74, field.Build0x4a());
		}
		if (flag)
		{
			PlayerRec playerRec2 = FindReplacementMaster(field);
			if (playerRec2?.Session != null)
			{
				field.Master = playerRec2.Session;
				field.MasterSlot = playerRec2.Slot;
				field.BroadcastField(60, RoomRosterFrames.MasterChanged925((byte)playerRec2.Slot, playerRec2.Session));
				Log.Info("room", "field {0}: master transferido para sesión {1}", field.Id, playerRec2.Session.Slot);
			}
		}
	}

	private static PlayerRec? FindReplacementMaster(Field field)
	{
		byte[] array = new byte[2] { 4, 3 };
		foreach (byte state in array)
		{
			PlayerRec playerRec = Array.Find(field.Slots, (PlayerRec record) => record.State == state && !record.Observer && record.Session != null);
			if (playerRec != null)
			{
				return playerRec;
			}
		}
		return Array.Find(field.Slots, (PlayerRec record) => record.Participant && record.Session != null);
	}

	public bool TryCloseField(ClientSession requester, out ClientSession[] members)
	{
		members = Array.Empty<ClientSession>();
		Field field = GetField(requester.FieldId);
		if (field == null)
		{
			return false;
		}
		lock (field.SyncRoot)
		{
			if (field.Master != requester)
			{
				return false;
			}
			members = field.Players.ToArray();
			ClientSession[] array = members;
			foreach (ClientSession clientSession in array)
			{
				field.Remove(clientSession);
				ClearFieldState(clientSession);
			}
			field.Master = null;
			field.MasterSlot = -1;
			field.State = 0;
			Bots.RemoveAllBots(field);
			lock (Fields)
			{
				Fields.Remove(field);
			}
			StopNativeBots(field.Id);
			Log.Info("room", "field {0} '{1}' cerrado por el anfitrión", field.Id, field.Name);
			return true;
		}
	}

	private static void ClearFieldState(ClientSession session)
	{
		session.FieldId = -1;
		session.FieldObserver = false;
		session.FieldSeat = 20;
		session.FieldObjectIndex = 20;
	}

	public WorldServer(WorldConfig cfg, WorldDatabase db, ICharacterDeleteNotifier? characterDeleteNotifier = null)
	{
		_cfg = cfg;
		_db = db;
		_chatModeration = BuildChatModeration();
		_characterDeleteNotifier = characterDeleteNotifier ?? new CharacterDeletePickupNotifier(cfg.CharacterDelete);
		_botEngine = new BotEngineCoordinator(cfg.BotEngine);
		_bot925Udp = new Lazy<Bot925UdpSender>(Bot925UdpSender.Bind);
	}

	public void WhisperSystem(ClientSession target, string message)
	{
		PlayerRec playerRec = GetField(target.FieldId)?.FindRec(target);
		if (playerRec != null)
		{
			try
			{
				target.SendMessage(71, FieldChatFrames.Message((byte)playerRec.Slot, message));
				return;
			}
			catch
			{
				return;
			}
		}
		byte channelSlot = (byte)((target.ChannelSlot != byte.MaxValue) ? target.ChannelSlot : 0);
		try
		{
			target.SendLobby(LobbyFrames.ChannelChat(channelSlot, message));
		}
		catch
		{
		}
	}

	public ClientSession? GetSession(ushort slot)
	{
		if (!_sessions.TryGetValue(slot, out ClientSession value))
		{
			return null;
		}
		return value;
	}

	public ClientSession? GetSessionByUdpEndpoint(IPEndPoint endpoint)
	{
		foreach (ClientSession value in _sessions.Values)
		{
			if (!value.Connected || !value.SlotActive)
			{
				continue;
			}
			IPEndPoint? udpEndpoint = value.UdpEndpoint1;
			if (udpEndpoint == null || !udpEndpoint.Equals(endpoint))
			{
				IPEndPoint? udpEndpoint2 = value.UdpEndpoint2;
				if (udpEndpoint2 == null || !udpEndpoint2.Equals(endpoint))
				{
					continue;
				}
			}
			return value;
		}
		return null;
	}

	private byte[]? AcceptUdpPort1Handshake(IPEndPoint endpoint, byte[] packet)
	{
		return AcceptUdpHandshake(endpoint, packet, 513, 0);
	}

	public byte[]? AcceptUdpPort2Handshake(IPEndPoint endpoint, byte[] packet)
	{
		return AcceptUdpHandshake(endpoint, packet, 514, 1);
	}

	private byte[]? AcceptUdpHandshake(IPEndPoint endpoint, byte[] packet, ushort type, byte endpointIndex)
	{
		if (!GameplayUdpHandshake.TryParse(packet, type, out var value))
		{
			return null;
		}
		ClientSession session = GetSession(value.Slot);
		if (session == null || !session.Connected || !session.SlotActive)
		{
			return null;
		}
		if (!IPAddress.TryParse(session.RemoteIp, out IPAddress address) || !UdpPeerAddress925.SameHost(address, endpoint.Address))
		{
			Log.Warn("udp", "[{0}] handshake rechazado: IP UDP {1} difere del TCP {2}", value.Slot, endpoint.Address, session.RemoteIp);
			return null;
		}
		if (value.SessionKey != session.UdpKey)
		{
			Log.Warn("udp", "[{0}] handshake rechazado: clave {1:X8} no válida", value.Slot, value.SessionKey);
			return null;
		}
		session.NotifyUdpReady(endpoint, value.AdvertisedEndpoint, endpointIndex);
		Field field = GetField(session.FieldId);
		if (field != null)
		{
			Bots.PublishBotLifecycles(field);
		}
		if (endpointIndex == 0)
		{
			_db.UpdateConnectionRealIpAsync(session.ConnectionLogId, value.AdvertisedEndpoint.Address.ToString());
		}
		Log.Info("udp", "[{0}] endpoint UDP{1} autenticado en {2}; P2P anunciado {3}", value.Slot, endpointIndex + 1, endpoint, value.AdvertisedEndpoint);
		return value.BuildEcho(endpointIndex);
	}

	public void SendGameplayTick(IPEndPoint to, byte seq)
	{
		_udpGame?.SendTick(to, seq, 10);
	}

	private async Task FieldEngineLoopAsync(CancellationToken ct)
	{
		Log.Ok("field", "motor de la partida (FieldEngine) iniciado");
		while (!ct.IsCancellationRequested)
		{
			try
			{
				Field[] array;
				lock (Fields)
				{
					array = Fields.ToArray();
				}
				Field[] array2 = array;
				foreach (Field field in array2)
				{
					if (field.State == 2)
					{
						MatchTick(field);
					}
					else if (field.State == 1 && !field.Settled)
					{
						await SettleMatchAsync(field);
					}
				}
			}
			catch (Exception ex)
			{
				Log.Debug("field", "engine tick: {0}", ex.Message);
			}
			await Task.Delay(100, ct).ContinueWith(delegate
			{
			}, TaskScheduler.Default);
		}
	}

	private async Task GameClockLoopAsync(CancellationToken ct)
	{
		GameplayTickMode tickMode = _cfg.GameplayClock.TickMode;
		int intervalMs = Math.Clamp(_cfg.GameplayClock.TickIntervalMs, 20, 5000);
		while (!ct.IsCancellationRequested)
		{
			try
			{
				Field[] array;
				lock (Fields)
				{
					array = Fields.ToArray();
				}
				Field[] array2 = array;
				foreach (Field field in array2)
				{
					lock (field.SyncRoot)
					{
						if (field.State != 2)
						{
							continue;
						}
						PlayerRec[] slots = field.Slots;
						foreach (PlayerRec playerRec in slots)
						{
							ClientSession session = playerRec.Session;
							if (session != null && playerRec.Occupied && session.UdpEndpoint != null && GameplayClockPolicy.SendsPeriodicTick(tickMode, session.GameplayClockFeedbackSeen))
							{
								session.GameSeq++;
								_udpGame?.SendTick(session.UdpEndpoint, session.GameSeq, 10);
							}
						}
						goto IL_016c;
					}
					IL_016c:
					if (field.BotCount > 0)
					{
						await SyncNativeBotsAsync(field, ct).ConfigureAwait(continueOnCapturedContext: false);
					}
				}
			}
			catch (Exception ex)
			{
				Log.Debug("field", "game clock: {0}", ex.Message);
			}
			await Task.Delay(intervalMs, ct).ContinueWith(delegate
			{
			}, TaskScheduler.Default);
		}
	}

	internal void NoteStatusBeat(int fieldId)
	{
		_fieldStatusBeat[fieldId] = Environment.TickCount64;
	}

	private void MatchTick(Field f)
	{
		long tickCount = Environment.TickCount64;
		lock (f.SyncRoot)
		{
			FieldVoteFinal fieldVoteFinal = f.TickVote(tickCount);
			if (fieldVoteFinal != null)
			{
				f.BroadcastFieldPlaying(95, FieldVoteFrames.ResultBody(fieldVoteFinal));
				Log.Info("vote", "field {0}: voto expirou/finalizou yes={1} no={2} abstain={3} penalidade={4}", f.Id, fieldVoteFinal.Yes, fieldVoteFinal.No, fieldVoteFinal.Abstain, fieldVoteFinal.PenaltyApplied);
			}
			if (f.Phase == MatchPhase.Playing && f.Mode != 0 && f.Warned30 == 0 && f.DeadlineMs - tickCount <= 30000)
			{
				f.Warned30 = 1;
				Log.Info("field", "field {0} round {1}: 30s restantes", f.Id, f.Round);
			}
			MatchLifecycleTransition matchLifecycleTransition = f.AdvanceLifecycle(tickCount);
			switch (matchLifecycleTransition.Event)
			{
			case MatchLifecycleEvent.EngageStarted:
				_fieldStatusBeat[f.Id] = tickCount;
				f.BroadcastLobby(FieldStatusFrame(f));
				f.MarkChristmasAnnounced();
				Bots.PublishBotLifecycles(f);
				break;
			case MatchLifecycleEvent.RoundTimedOut:
				f.BroadcastFieldPlaying(74, f.Build0x4a());
				LadderRoundEnded(f);
				break;
			case MatchLifecycleEvent.NextRoundStarted:
				f.BroadcastLobby(NewRoundFrame(f));
				f.MarkChristmasAnnounced();
				Bots.PublishBotLifecycles(f);
				Log.Ok("field", "field {0} -> round {1}/{2} (w0={3} w1={4})", f.Id, f.Round, f.MaxRounds, f.Wins0, f.Wins1);
				break;
			case MatchLifecycleEvent.MatchEnded:
			{
				if (!f.IsLadder)
				{
					f.BroadcastLobby(f.BuildMatchEnd(matchLifecycleTransition.Reason));
				}
				Bots.PublishBotLifecycles(f);
				_fieldStatusBeat.TryRemove(f.Id, out var _);
				if (f.IsLadder)
				{
					ReturnLadderPlayersToLobby(f);
				}
				break;
			}
			}
			DeliverZombieRound(f, tickCount);
			int statusBeatMs = _cfg.GameplayClock.StatusBeatMs;
			if (matchLifecycleTransition.Event == MatchLifecycleEvent.None && f.Phase == MatchPhase.Playing && f.Mode != 0 && statusBeatMs > 0 && (!_fieldStatusBeat.TryGetValue(f.Id, out var value2) || tickCount - value2 >= statusBeatMs))
			{
				_fieldStatusBeat[f.Id] = tickCount;
				BeatUnspawnedSeats(f);
			}
		}
	}

	private void BeatUnspawnedSeats(Field f)
	{
		int statusBeatMs = _cfg.GameplayClock.StatusBeatMs;
		PlayerRec[] slots = f.Slots;
		foreach (PlayerRec playerRec in slots)
		{
			ClientSession session = playerRec.Session;
			if (session == null || !playerRec.Occupied || !GameplayClockPolicy.NeedsStatusBeat(statusBeatMs, session.PlayerSpawnMatchId, session.GameplayStatusBeatMatchId, f.MatchId))
			{
				continue;
			}
			try
			{
				byte[] array = StatusResendFrame(f, session);
				if (array != null)
				{
					session.SendEncryptedFrame(array);
				}
				session.GameplayStatusBeatMatchId = f.MatchId;
			}
			catch
			{
			}
		}
	}

	private async Task SettleMatchAsync(Field f)
	{
		MatchSettlementSnapshot snapshot;
		lock (f.SyncRoot)
		{
			if (f.Settled)
			{
				return;
			}
			if (f.Mode == 0)
			{
				f.Settled = true;
				return;
			}
			if (f.MatchId == Guid.Empty)
			{
				Log.Error("field", "field {0}: match sin identidade; settle adiado", f.Id);
				return;
			}
			snapshot = CaptureSettlement(f);
			if (snapshot.Players.Count == 0)
			{
				f.Settled = true;
				return;
			}
		}
		if (!_settlementsInFlight.TryAdd(snapshot.MatchId, 0))
		{
			return;
		}
		try
		{
			MatchSettlementEntry[] entries = snapshot.Players.Select((MatchSettlementPlayer player) => new MatchSettlementEntry(player.CharacterId, player.Win, player.Lose, player.Draw)).ToArray();
			if (!(await _db.SettleMatchAsync(snapshot.MatchId, (IReadOnlyCollection<MatchSettlementEntry>)(object)entries)))
			{
				return;
			}
			if (_settlementsApplied.TryAdd(snapshot.MatchId, 0))
			{
				foreach (MatchSettlementPlayer player in snapshot.Players)
				{
					player.Session.CharWin += (uint)player.Win;
					player.Session.CharLose += (uint)player.Lose;
					player.Session.CharDraw += (uint)player.Draw;
					Log.Ok("field", "field {0} settle: char {1} seat {2} -> {3} (score {4})", snapshot.FieldId, player.CharacterId, player.Seat, (player.Win != 0) ? "WIN" : ((player.Lose != 0) ? "LOSE" : "DRAW"), player.ResultPoints);
				}
			}
			bool flag = snapshot.ClanWar != null;
			if (flag)
			{
				flag = !(await SettleClanWarAsync(snapshot.MatchId, snapshot.ClanWar));
			}
			if (flag)
			{
				return;
			}
			flag = snapshot.Ladder != null && !f.LadderResultsSent;
			if (flag)
			{
				flag = !(await SettleLadderMatchAsync(snapshot.MatchId, snapshot.Ladder));
			}
			if (flag)
			{
				return;
			}
			lock (f.SyncRoot)
			{
				if (f.MatchId == snapshot.MatchId && f.State == 1)
				{
					f.Settled = true;
				}
			}
		}
		finally
		{
			_settlementsInFlight.TryRemove(snapshot.MatchId, out var _);
		}
	}

	internal Task SettleEndedMatchAsync(Field field)
	{
		return SettleMatchAsync(field);
	}

	private static MatchSettlementSnapshot CaptureSettlement(Field field)
	{
		byte winner = (byte)((field.Wins0 <= field.Wins1) ? ((field.Wins1 > field.Wins0) ? 1 : 2) : 0);
		List<MatchSettlementPlayer> list = new List<MatchSettlementPlayer>();
		PlayerRec[] slots = field.Slots;
		foreach (PlayerRec playerRec in slots)
		{
			ClientSession session = playerRec.Session;
			if (session != null && playerRec.Participant && session.ActiveCharId > 0)
			{
				int win;
				int lose;
				int draw;
				if (field.Mode == 9)
				{
					(win, lose, draw) = Field.ZombieMatchOutcome(playerRec);
				}
				else
				{
					(win, lose, draw) = MatchOutcome(playerRec.Team, winner);
				}
				list.Add(new MatchSettlementPlayer(session, session.ActiveCharId, playerRec.Slot, playerRec.ResultPoints, win, lose, draw));
			}
		}
		return new MatchSettlementSnapshot(field.MatchId, field.Id, list, CaptureClanWar(field, winner), CaptureLadder(field, winner));
	}

	private static (int Win, int Lose, int Draw) MatchOutcome(byte team, byte winner)
	{
		if (winner != 2)
		{
			if (team != winner)
			{
				return (Win: 0, Lose: 1, Draw: 0);
			}
			return (Win: 1, Lose: 0, Draw: 0);
		}
		return (Win: 0, Lose: 0, Draw: 1);
	}

	public void NotifyPlayerReady(Field f, ClientSession s)
	{
		lock (f.SyncRoot)
		{
			long tickCount = Environment.TickCount64;
			switch (f.OnPlayerReady(s, tickCount))
			{
			case PlayerReadyTransition.Started:
			{
				_fieldStatusBeat[f.Id] = tickCount;
				f.BroadcastLobby(FieldStatusFrame(f));
				f.MarkChristmasAnnounced();
				Bots.PublishBotLifecycles(f);
				int num2 = 0;
				PlayerRec[] slots = f.Slots;
				foreach (PlayerRec playerRec in slots)
				{
					if (playerRec.InMatch && playerRec.Session != null)
					{
						num2 += f.ReplayInitialMovementsTo(playerRec.Session);
					}
				}
				Log.Ok("field", "[{0}] partida iniciada no field {1} (0x48 a {2} player(s), replay 0x4B={3})", s.Slot, f.Id, f.CountPlaying(), num2);
				break;
			}
			case PlayerReadyTransition.JoinedPlaying:
			{
				byte[] array = StatusResendFrame(f, s);
				if (array != null)
				{
					s.SendEncryptedFrame(array);
				}
				int num = f.ReplayInitialMovementsTo(s);
				Log.Info("field", "[{0}] entró en el round en andamento del field {1} (replay 0x4B={2})", s.Slot, f.Id, num);
				break;
			}
			case PlayerReadyTransition.JoinedRoundEnd:
				s.SendMessage(74, f.Build0x4a());
				Log.Info("field", "[{0}] sincronizó intermedio del field {1}", s.Slot, f.Id);
				break;
			case PlayerReadyTransition.Waiting:
				Log.Info("field", "[{0}] field {1}: carga confirmada; esperando a {2} player(s)", s.Slot, f.Id, f.CountReady());
				break;
			default:
			{
				string text = f.FindRec(s)?.State.ToString() ?? "ausente";
				Log.Info("field", "[{0}] field {1}: 0x48 ignorado para state={2} fase={3}", s.Slot, f.Id, text, f.Phase);
				break;
			}
			}
		}
	}

	public void SetLocked(bool locked)
	{
		Locked = locked;
	}

	public void DisconnectNonGm(byte reason)
	{
		foreach (ClientSession value in _sessions.Values)
		{
			if (value.Status != 0 && !value.IsGm)
			{
				value.Disconnect(reason);
			}
		}
	}

	public async Task StartAsync()
	{
		_cts = new CancellationTokenSource();
		_listener = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
		_listener.SetSocketOption(SocketOptionLevel.Socket, SocketOptionName.ReuseAddress, optionValue: true);
		_listener.Bind(new IPEndPoint(_cfg.ListenAddress, _cfg.Port));
		_listener.Listen(128);
		Log.Ok("world", "Conexión TCP del juego disponible en {0}:{1}", _cfg.ListenAddress, _cfg.Port);
		_broker = new BrokerLink(_cfg, GetStats, AcceptUdpPort1Handshake, _cfg.BrokerCode);
		_broker.Start();
		int num = ((_cfg.UdpPort2 != _cfg.Port) ? _cfg.UdpPort2 : _cfg.UdpPort1);
		if (num != _cfg.Port)
		{
			_udpGame = new UdpGameplay(this, num, _cfg.UdpRelayCompatibilityEnabled, _cfg.UdpRelayPacketsPerSecond, _cfg.UdpRelayBurst);
			_udpGame.Start();
		}
		Socket gameListener = _listener;
		Task.Run(() => AcceptLoopAsync(gameListener, ladder: false, _cts.Token));
		StartLadderListener();
		Task.Run(() => FieldEngineLoopAsync(_cts.Token));
		Task.Run(() => GameClockLoopAsync(_cts.Token));
		await _db.PingAsync();
		await _db.EnsureSchemaAsync();
		PuConfig = await _db.LoadPuConfigAsync();
		Log.Ok("shop", "pu_config: precio={0}/{1} bonificación={2} {3}d  xp×{4} gold×{5}{6}", PuConfig.Price, PuConfig.RenewalPrice, PuConfig.BonusPoints, PuConfig.DurationDays, PuConfig.ExpMult, PuConfig.GoldMult, PuConfig.PromoActive ? " (promo ON)" : "");
		EnchantConfig = await _db.LoadEnchantConfigAsync();
		Log.Ok("enchant", "config: {0} catalizador(es)  evento×{1} PU×{2}", EnchantConfig.CatalyzerCount, EnchantConfig.EventMult, EnchantConfig.PuMult);
		await LoadItemDefsCacheAsync();
		_levelCurve = await _db.LoadLevelCurveAsync();
		Log.Ok("level", "tabla de niveles cargada: {0} entradas (classlevelinfo)", _levelCurve.Count);
		_clientLevelCurve = PlayerCurve925Loader.TryLoad();
		LoadGachaCatalog();
		LoadDecomposeTable();
		Log.Ok("level", "subida de nivel de personajes: {0}", (_clientLevelCurve != null) ? $"curva del cliente (players.dat, {_clientLevelCurve.Count} entradas)" : "classlevelinfo + regla del 40 % (players.dat no disponible)");
		Dictionary<(int Npc, byte Level), long> clientCurve = CreatureCurve925Loader.TryLoad();
		Dictionary<(int, byte), long> dictionary = clientCurve;
		if (dictionary == null)
		{
			dictionary = await _db.LoadCellLevelCurveAsync();
		}
		_cellLevelCurve = dictionary;
		_cellLevel99Cap = CellLevelExp(0, 99).GetValueOrDefault();
		Log.Ok("level", "tabla de niveles de criaturas cargada: {0} entradas ({1}), límite de nivel 99={2}", _cellLevelCurve.Count, (clientCurve != null) ? "creatures.dat del cliente" : "npcinfo", _cellLevel99Cap);
		IReadOnlyList<StageContentDefinition> stageContent = StageContentLoader.LoadEmbedded();
		await _db.SynchronizeStageCatalogAsync(stageContent);
		_stageCatalog = new StageCatalog(await _db.LoadStageCatalogAsync(), stageContent);
		int num2 = stageContent.Count((StageContentDefinition stage) => stage.Ranks.Count > 0 && !stage.RankThresholdsConsistent);
		int num3 = stageContent.Count((StageContentDefinition stage) => !stage.FlowReferencesConsistent);
		int num4 = stageContent.Count((StageContentDefinition stage) => !stage.FlowNamesUnique);
		Log.Ok("stage", "catálogo cargado: {0} stages (stageinfo + LevelData v925)", _stageCatalog.Count);
		if (num2 + num3 + num4 > 0)
		{
			Log.Info("stage", "datos originales del cliente v925, sin efecto en el servidor: {0} stages con umbrales de clasificación atípicos, {1} con referencias de flujo sin destino, {2} con nombres de flujo repetidos", num2, num3, num4);
		}
		if (_stageCatalog.Count != 83)
		{
			Log.Warn("stage", "catálogo incompleto: esperado={0} actual={1}", 83, _stageCatalog.Count);
		}
		_questCatalog = QuestCatalogLoader.LoadEmbedded();
		await _db.SynchronizeQuestCatalogAsync(_questCatalog);
		Log.Ok("quest", "catálogo v925 cargado: {0} misiones, {1} tutoriales, {2} recompensas tutoriales", _questCatalog.Quests.Count, _questCatalog.TutorialQuests.Count, _questCatalog.TutorialRewards.Count);
		_eventRulesCatalog = EventRulesCatalogLoader.LoadEmbedded();
		await _db.SynchronizeEventRulesCatalogAsync(_eventRulesCatalog);
		Log.Ok("event", "catálogo v925 cargado: {0} mapas con recompensas, {1} efectos de equipo, {2} descuentos", _eventRulesCatalog.StageRewards.Count, _eventRulesCatalog.EquipmentEffects.Count, _eventRulesCatalog.SpecialDiscounts.Count);
		_achievementCatalog = AchievementCatalogLoader.LoadEmbedded();
		await _db.SynchronizeAchievementCatalogAsync(_achievementCatalog);
		Log.Ok("achievement", "catálogo v925 cargado: {0} logros, {1} sublogros, {2} efectos", _achievementCatalog.Main.Count, _achievementCatalog.Sub.Count, _achievementCatalog.Effects.Count);
		Task.Run(() => ConfigReloadLoopAsync(_cts.Token));
		Task.Run(() => InventoryExpirationLoopAsync(_cts.Token));
		Task.Run(() => LoginRewardLoopAsync(_cts.Token));
		Task.Run(() => MailNoticeLoopAsync(_cts.Token));
		StartLimitedSale(_cts.Token);
		Task.Run(() => PanelAnnouncementLoopAsync(_cts.Token));
		StartEventSchedule(_cts.Token);
		Task.Run(() => PowerUserExpirationLoopAsync(_cts.Token));
		PublishServerStatus(online: true);
		Task.Run(() => ServerStatusLoopAsync(_cts.Token));
		Log.Ok("world", "World listo (ServerId={0})", _cfg.ServerId);
	}

	private async Task ServerStatusLoopAsync(CancellationToken cancellationToken)
	{
		while (!cancellationToken.IsCancellationRequested)
		{
			try
			{
				await Task.Delay(TimeSpan.FromSeconds(2L), cancellationToken);
			}
			catch (OperationCanceledException)
			{
				break;
			}
			PublishServerStatus(online: true);
		}
	}

	private void PublishServerStatus(bool online)
	{
		try
		{
			ServerStatusSnapshotStore.Write(new ServerStatusSnapshot(online, online ? CurrentUsers : 0, MaxUser, DateTimeOffset.UtcNow));
			string[] accountHashes = (online ? (from session in _sessions.Values
				where session.Authenticated
				select ActiveAccountSnapshotStore.Hash(session.UserId)).Distinct<string>(StringComparer.Ordinal).ToArray() : Array.Empty<string>());
			ActiveAccountSnapshotStore.Write(new ActiveAccountSnapshot(online, accountHashes, DateTimeOffset.UtcNow));
		}
		catch (Exception ex)
		{
			Log.Warn("world", "error al publicar status: {0}", ex.Message);
		}
	}

	private async Task ConfigReloadLoopAsync(CancellationToken ct)
	{
		while (!ct.IsCancellationRequested)
		{
			try
			{
				await Task.Delay(TimeSpan.FromSeconds(15L), ct);
			}
			catch (OperationCanceledException)
			{
				break;
			}
			try
			{
				if (_cfg.ReloadGmPolicy())
				{
					Log.Ok("gm", "modo GM {0} (worldserver.ini recargado)", _cfg.GmEnabled ? "ativado" : "desativado");
				}
			}
			catch (Exception ex2)
			{
				Log.Warn("config", "reload GM: {0}", ex2.Message);
			}
			try
			{
				EnchantConfig ench = await _db.LoadEnchantConfigAsync();
				if (ench.CatalyzerCount != 0)
				{
					bool changed = ench.EventMult != EnchantConfig.EventMult || ench.PuMult != EnchantConfig.PuMult;
					EnchantConfig = ench;
					PuConfig = await _db.LoadPuConfigAsync();
					if (changed)
					{
						Log.Ok("enchant", "configuración recargada: evento×{0} PU×{1}", ench.EventMult, ench.PuMult);
					}
				}
			}
			catch (Exception ex3)
			{
				Log.Warn("db", "reload de config: {0}", ex3.Message);
			}
		}
	}

	public int NextLevelExp(byte cls, byte level)
	{
		if (!_levelCurve.TryGetValue((cls, level), out var value))
		{
			return 0;
		}
		return value;
	}

	public int LevelUpThreshold(byte cls, byte level)
	{
		if (_clientLevelCurve == null)
		{
			return CharacterProgression.TwoFifthsThreshold((byte next) => NextLevelExp(cls, next), level);
		}
		if (!_clientLevelCurve.TryGetValue((cls, level), out var value))
		{
			return 0;
		}
		return value;
	}

	private async Task SettleCharacterLevelsAsync(ClientSession s, CharacterInfo ch)
	{
		CharacterInfo ch2 = ch;
		CharacterProgressionState before = new CharacterProgressionState(Math.Max(0, ch2.Exp), (byte)((ch2.Level == 0) ? 1 : ch2.Level), ch2.LevelPoint);
		CharacterProgressionState after = CharacterProgression.Project(before, 0u, (byte level) => LevelUpThreshold(ch2.Class, level));
		if (after.Level != before.Level)
		{
			await _db.UpdateCharacterLevelAsync(ch2.Id, after.Level, after.LevelPoint);
			Log.Ok("level", "[{0}] char {1} LEVEL UP -> {2} (+{3} nivel(es), exp total {4}) al listar", s.Slot, ch2.Id, after.Level, after.Level - before.Level, ch2.Exp);
			ch2.Level = after.Level;
			ch2.LevelPoint = after.LevelPoint;
			if (ch2.Id == s.PreviewCharId)
			{
				s.CharLevel = after.Level;
				s.CharLevelPoint = after.LevelPoint;
			}
		}
	}

	public ItemDef? FindItemDef(int itemId)
	{
		if (!_itemDefs.TryGetValue(itemId, out ItemDef value))
		{
			return null;
		}
		return value;
	}

	public bool IsBoxDisplayable(int itemId)
	{
		ItemDef itemDef = FindItemDef(itemId);
		if (itemDef == null)
		{
			return false;
		}
		return itemDef.Type != 8;
	}

	public bool IsSet(int itemId)
	{
		return ((int?)FindItemDef(itemId)?.Type).GetValueOrDefault() == 10;
	}

	public IReadOnlyList<int> ExpandSetMembers(int setItemId)
	{
		ItemDef itemDef = FindItemDef(setItemId);
		if (itemDef == null || itemDef.Type != 10)
		{
			return Array.Empty<int>();
		}
		List<int> list = new List<int>(6);
		int[] array = new int[6] { itemDef.Hit1, itemDef.Hit2, itemDef.Hit3, itemDef.Hit4, itemDef.CHit, itemDef.Ap };
		foreach (int num in array)
		{
			if (num > 0 && FindItemDef(num) != null)
			{
				list.Add(num);
			}
		}
		return list;
	}

	public async Task LoadItemDefsCacheAsync()
	{
		List<ItemDef> list = await _db.LoadItemDefsAsync();
		Dictionary<int, ItemDef> map = new Dictionary<int, ItemDef>(list.Count);
		foreach (ItemDef item in list)
		{
			map[item.Id] = item;
		}
		string path = Environment.GetEnvironmentVariable("RAKION_ITEMS925") ?? throw new InvalidOperationException("Falta la ruta del catálogo v925.");
		Catalog925.ApplyResult applyResult = Catalog925.Apply(map, path);
		Log.Ok("shop", "Catálogo v925: precios, moneda, clase y nivel adaptados para {0} objetos; {1} importados del catálogo", applyResult.Adapted, applyResult.Added.Count);
		int num = await _db.EnsureItemCatalogAsync(new List<ItemDef>(map.Values));
		Log.Ok("shop", "iteminfo: catálogo v925 sincronizado ({0} operaciones)", num);
		List<ItemDef> list2 = new List<ItemDef>();
		foreach (ItemDef value in map.Values)
		{
			if (value.Type == 10 && value.Hit1 > 0)
			{
				list2.Add(value);
			}
		}
		if (list2.Count > 0)
		{
			int num2 = await _db.UpdateItemSetCompositionAsync(list2);
			Log.Ok("shop", "iteminfo: composición de {0} set(s) actualizada desde el catálogo v925", num2);
		}
		_itemDefs = map;
		Log.Ok("shop", "catálogo de objetos cargado: {0} definiciones", map.Count);
		PacketTrace.Start();
		if (PacketTrace.Enabled)
		{
			Log.Ok("boot", "traza de paquetes en {0} (opcodes desconocidos tolerados: {1})", PacketTrace.FilePath, PacketTrace.LenientUnknownOpcodes);
		}
	}

	public void Stop()
	{
		try
		{
			_cts?.Cancel();
		}
		catch
		{
		}
		_broker?.Stop();
		try
		{
			_listener?.Close();
		}
		catch
		{
		}
		try
		{
			_ladderListener?.Close();
		}
		catch
		{
		}
		_udpGame?.Stop();
		if (_bot925Udp.IsValueCreated)
		{
			_bot925Udp.Value.Dispose();
		}
		_botEngine.DisposeAsync().AsTask().GetAwaiter()
			.GetResult();
		PublishServerStatus(online: false);
	}

	private async Task AcceptLoopAsync(Socket listener, bool ladder, CancellationToken ct)
	{
		while (!ct.IsCancellationRequested)
		{
			Socket socket;
			try
			{
				socket = await listener.AcceptAsync(ct);
			}
			catch (OperationCanceledException)
			{
				break;
			}
			catch (ObjectDisposedException)
			{
				break;
			}
			catch (Exception ex3)
			{
				Log.Error("world", "accept: {0}", ex3.Message);
				continue;
			}
			if (!TryAllocateSlot(out var slot))
			{
				Log.Warn("world", "sin slots libres (max {0}) — rechazando {1}", MaxUser, (socket.RemoteEndPoint as IPEndPoint)?.Address?.ToString() ?? "?");
				try
				{
					socket.Close();
				}
				catch
				{
				}
			}
			else
			{
				socket.NoDelay = true;
				ClientSession clientSession = new ClientSession(socket, slot, this)
				{
					IsLadder = ladder
				};
				_sessions[slot] = clientSession;
				clientSession.Start();
			}
		}
	}

	private bool TryAllocateSlot(out ushort slot)
	{
		if (!TryPickSessionSlot(_sessions.ContainsKey, _nextSlotHint, MaxUser, out slot))
		{
			return false;
		}
		_nextSlotHint = slot;
		return true;
	}

	internal static bool TryPickSessionSlot(Func<ushort, bool> taken, int hint, int maxUser, out ushort slot)
	{
		int num = maxUser - 1;
		for (int i = 0; i < num; i++)
		{
			ushort num2 = (ushort)((hint + i) % num + 1);
			if (!taken(num2))
			{
				slot = num2;
				return true;
			}
		}
		slot = 0;
		return false;
	}

	public async Task OnLoginSuccessAsync(ClientSession s, string account, string password, ushort tail)
	{
		ClientSession s2 = s;
		string account2 = account;
		if (_cfg.AuthType == 0)
		{
			WorldDatabase.Account account3 = await _db.AuthenticateCredentialAsync(account2, password, _cfg.AllowPasswordLogin, _cfg.RequiredClientBuild);
			if (account3 == null)
			{
				Log.Warn("auth", "[{0}] credenciales rechazadas (datos ocultos)", s2.Slot);
				s2.SendLoginError(1);
				return;
			}
			s2.Authority = account3.Authority;
			s2.Country = account3.Country;
			s2.SubStatus = (byte)((account3.Authority > 0) ? 52 : 0);
		}
		AccessBanKind accessBanKind = await _db.CheckAccessBanAsync(account2, s2.RemoteIp);
		if (accessBanKind != 0)
		{
			Log.Warn("auth", "[{0}] entrada bloqueada por {1}: cuenta '{2}' desde {3}", s2.Slot, accessBanKind, account2, s2.RemoteIp);
			s2.SendLoginError(1);
			return;
		}
		lock (_sessions)
		{
			if (_sessions.Values.Any((ClientSession other) => other != s2 && other.Authenticated && string.Equals(other.UserId, account2, StringComparison.OrdinalIgnoreCase)))
			{
				Log.Warn("auth", "[{0}] cuenta '{1}' ya conectada", s2.Slot, account2);
				s2.SendLoginError(2);
				return;
			}
			s2.SlotActive = true;
			s2.Authenticated = true;
			s2.UserId = account2;
			s2.Status = 2;
			s2.CharName = account2;
			s2.GroupId = ((Groups.Count > 0) ? Groups[0].Id : 0);
			Interlocked.Increment(ref _currentUsers);
		}
		PublishServerStatus(online: true);
		await LoadAndLogAsync(s2, s2.UserId);
		if (s2.IsLadder && LadderEnabled)
		{
			CharList loginCharList = s2.LoginCharList;
			if ((object)loginCharList != null)
			{
				foreach (var (characterId, record) in await LoadLadderAsync(loginCharList.Chars.Select((CharSummary c) => c.CharacterId)))
				{
					s2.SetLadder(characterId, record);
				}
			}
		}
		s2.SendLoginResponse();
	}

	private async Task LoadAndLogAsync(ClientSession s, string userId)
	{
		WorldDatabase.GameInfo gi = await _db.LoadGameInfoAsync(userId);
		if (gi == null)
		{
			Log.Warn("login", "[{0}] '{1}' autenticado pero sin usergameinfo (DB no disponible?)", s.Slot, userId);
			return;
		}
		s.Game = new WorldDatabaseInfo
		{
			UserId = gi.Id,
			Name = gi.Name,
			CharName = gi.CharName,
			Gold = gi.Gold,
			Bag = gi.Bag,
			CharacterSlots = gi.CharacterSlots
		};
		s.GameInfoId = gi.Id;
		s.BuddyName = gi.BuddyName;
		s.TutorialClear = gi.TutorialClear;
		s.Gold = ((gi.Gold >= 0) ? ((uint)gi.Gold) : 0u);
		await _db.EnsureCashWalletAsync(userId);
		int num = await _db.GetCashAsync(userId);
		s.Cash = ((num >= 0) ? ((uint)num) : 0u);
		if (_cfg.Chat.Enabled)
		{
			ChatPersistenceState chatPersistenceState = await _db.LoadChatStateAsync(userId);
			s.ChatState.Load(chatPersistenceState.MutedUntilUtc, chatPersistenceState.BlockedAccounts);
		}
		s.BagCount = gi.Bag;
		ClientSession clientSession = s;
		clientSession.Refine = await _db.LoadRefineStateAsync(gi.Id);
		s.CharacterSlotCount = gi.CharacterSlots;
		s.StageLevelFreeMarker = gi.StageLevelFreeMarker;
		s.ServerTimeMarker = gi.CurrentMinuteMarker;
		s.PowerTimeMarker = gi.PowerTimeMarker;
		s.ClanId = gi.ClanId;
		s.ClanGrade = gi.ClanGrade;
		s.PowerLevelPoint = ((gi.PowerLevelPoint >= 0) ? ((uint)gi.PowerLevelPoint) : 0u);
		s.PuActive = gi.PuActive;
		s.ExpBonusActive = gi.PuActive;
		s.PuExpiresAt = gi.PuExpiresAt;
		clientSession = s;
		clientSession.PowerPackExpiresAt = (await _db.LoadPowerPackAsync(gi.Id))?.Ends;
		if (await _db.PurgeExpiredInventoryAsync(gi.Id) < 0)
		{
			Log.Warn("login", "[{0}] limpieza de objetos vencidos falló; loads mantendrán el filtro", s.Slot);
		}
		if (gi.PuActive)
		{
			Log.Info("shop", "[{0}] PU ATIVO -> bônus xp×{1} gold×{2}", s.Slot, PuConfig.EffectiveExpMult(DateTime.Now), PuConfig.EffectiveGoldMult(DateTime.Now));
		}
		CharacterInfo ch = await _db.LoadActiveCharacterAsync(gi.Id);
		if (ch != null)
		{
			s.PreviewCharId = ch.Id;
			s.CharClass = ch.Class;
			s.CharExp = ((ch.Exp >= 0) ? ch.Exp : 0);
			s.CharLevel = (byte)((ch.Level == 0) ? 1 : ch.Level);
			s.CharWin = ((ch.Win >= 0) ? ((uint)ch.Win) : 0u);
			s.CharLose = ((ch.Lose >= 0) ? ((uint)ch.Lose) : 0u);
			s.CharDraw = ((ch.Draw >= 0) ? ((uint)ch.Draw) : 0u);
			s.CharLevelPoint = ch.LevelPoint;
			s.PotionSlotCount = ch.PotionSlots;
			s.Effects = ch.Effects;
			s.Advance = ch.Advance;
			s.Stats[0] = ch.Hit1;
			s.Stats[1] = ch.Hit2;
			s.Stats[2] = ch.Hit3;
			s.Stats[3] = ch.Hit4;
			s.Stats[4] = ch.Chit;
			s.Stats[5] = ch.Hp;
			s.Stats[6] = ch.Ap;
			s.Stats[7] = ch.AttackSpeed;
			s.Stats[8] = ch.Speed;
			s.Stats[9] = ch.Maxcp;
			if (s.CharName.Length == 0)
			{
				s.CharName = ch.Name;
			}
			InventoryHydration inventory = await HydrateInventoryAsync(s, ch, "login");
			clientSession = s;
			clientSession.StageRanks = await _db.LoadStageRanksAsync(ch.Id);
			Log.Ok("login", "[{0}] personaje activo='{1}' id={2} class={3} lvl={4} objetos={5} box={6}{7}", s.Slot, ch.Name, ch.Id, ch.Class, ch.Level, inventory.ActiveItems, inventory.VisibleStorageItems, (inventory.HiddenStorageItems > 0) ? $" (+{inventory.HiddenStorageItems} no-gear ocultos)" : "");
		}
		else
		{
			Log.Warn("login", "[{0}] '{1}' sin personaje activo (characterinfo.used=1 ausente)", s.Slot, userId);
		}
		await RefreshCharacterSelectIdentityAsync(s);
		clientSession = s;
		clientSession.ConnectionLogId = await _db.LogUserConnectAsync(new ConnectionLogStart(gi.Id, userId, _cfg.ServerId, s.RemoteIp, s.Country));
		Log.Ok("login", "[{0}] '{1}' autenticado (char='{2}', gold={3}, cash={4}) — {5}/{6} online", s.Slot, userId, gi.CharName, s.Gold, s.Cash, CurrentUsers, MaxUser);
	}

	private async Task<CharList> BuildLoginCharListAsync(ClientSession s, IReadOnlyList<CharacterInfo>? loadedCharacters = null)
	{
		IReadOnlyList<CharacterInfo> readOnlyList = loadedCharacters;
		if (readOnlyList == null)
		{
			readOnlyList = await _db.LoadCharactersAsync(s.GameInfoId);
		}
		IReadOnlyList<CharacterInfo> readOnlyList2 = readOnlyList;
		int previewCharacterId = ((s.ActiveCharId > 0) ? s.ActiveCharId : s.PreviewCharId);
		byte slotCount = CharacterSlotPolicy.Normalize(s.CharacterSlotCount);
		CharacterInfo previewChar = readOnlyList2.FirstOrDefault((CharacterInfo c) => c.Id == previewCharacterId) ?? ((readOnlyList2.Count > 0) ? readOnlyList2[0] : null);
		List<CharSummary> summaries = new List<CharSummary>(readOnlyList2.Count);
		foreach (CharacterInfo ch in readOnlyList2)
		{
			if (ch.Slot >= slotCount)
			{
				Log.Warn("character", "[{0}] char id={1} slot={2} excede las {3} casillas del perfil; no se envía en 0x0C", s.Slot, ch.Id, ch.Slot, slotCount);
				continue;
			}
			await SettleCharacterLevelsAsync(s, ch);
			byte[] ranks = await _db.LoadStageRanksAsync(ch.Id);
			List<UserItem> items = await _db.LoadItemsAsync(ch.Id);
			items = await NormalizeLegacyActiveSlotsAsync(s.GameInfoId, ch.Id, items, "login");
			if (ch.Id == previewChar?.Id)
			{
				s.LoginActiveZone = BuildLoginActiveZoneRecords(items);
			}
			List<CharSummary> list = summaries;
			CharacterInfo ch2 = ch;
			IReadOnlyList<UserItem> items2 = items;
			byte[] ranks2 = ranks;
			list.Add(BuildCharSummary(ch2, items2, ranks2, await _db.LoadQuickslotAsync(s.GameInfoId, ch.Id)));
		}
		IReadOnlyDictionary<int, KillRanking> readOnlyDictionary = await _db.LoadKillRankingsAsync((IReadOnlyCollection<int>)(object)summaries.Select((CharSummary summary) => summary.CharacterId).ToArray(), KillRankingDay());
		if (readOnlyDictionary != null)
		{
			for (int i = 0; i < summaries.Count; i++)
			{
				summaries[i] = summaries[i]with
				{
					Kills = readOnlyDictionary.GetValueOrDefault(summaries[i].CharacterId)
				};
			}
		}
		ClanLoginSnapshot clanLoginSnapshot = ((!_cfg.Clan.Enabled) ? ClanLoginSnapshot.Empty : (await _db.LoadClanLoginSnapshotAsync(s.GameInfoId, s.ClanId)));
		ClanLoginSnapshot clanLoginSnapshot2 = clanLoginSnapshot;
		s.SetClanBadge((clanLoginSnapshot2.Id > 0) ? clanLoginSnapshot2.Name : "", clanLoginSnapshot2.Emblem);
		if (clanLoginSnapshot2.Id > 0)
		{
			Log.Info("clan", "[{0}] clan {1} '{2}' grado {3}, emblema {4}/{5}/{6} ({7})", s.Slot, clanLoginSnapshot2.Id, clanLoginSnapshot2.Name, clanLoginSnapshot2.Grade, clanLoginSnapshot2.Emblem.Background, clanLoginSnapshot2.Emblem.Ribbon, clanLoginSnapshot2.Emblem.Pattern, clanLoginSnapshot2.Emblem.IsDrawable ? "dibujable" : "NO dibujable: no se muestra");
		}
		return new CharList
		{
			DisplayName = (string.IsNullOrEmpty(s.BuddyName) ? s.CharName : s.BuddyName),
			Clan = clanLoginSnapshot2,
			NetworkSlot = s.Slot,
			Country = checked((ushort)Math.Clamp(s.Country, 0, 65535)),
			SlotCount = slotCount,
			Gold = s.Gold,
			Cash = s.Cash,
			PowerPackMarker = s.PowerPackMarker,
			ServerTimeMarker = s.ServerTimeMarker,
			PowerTimeMarker = s.PowerTimeMarker,
			PowerLevelPoint = (ushort)Math.Min(s.PowerLevelPoint, 65535u),
			Chars = summaries
		};
	}

	private async Task RefreshCharacterSelectIdentityAsync(ClientSession session)
	{
		IReadOnlyList<CharacterInfo> characters = await _db.LoadCharactersAsync(session.GameInfoId);
		CharacterInfo first = ((characters.Count > 0) ? characters[0] : null);
		if (first != null && !string.Equals(session.BuddyName, first.Name, StringComparison.Ordinal))
		{
			BuddyNameChangeResult buddyNameChangeResult = await ChangeBuddyNameAsync(session, first.Name);
			if (buddyNameChangeResult != 0)
			{
				Log.Warn("character", "[{0}] no sincronizó buddyname con primer char='{1}': {2}", session.Slot, first.Name, buddyNameChangeResult);
			}
		}
		session.LoginCharList = await BuildLoginCharListAsync(session, characters);
	}

	private List<ActiveZone925Frames.Record> BuildLoginActiveZoneRecords(IReadOnlyList<UserItem> items)
	{
		List<ActiveZone925Frames.Record> list = new List<ActiveZone925Frames.Record>(items.Count);
		foreach (UserItem item in items)
		{
			if (item.Slot < 17 && item.ItemId > 0 && item.ItemId <= 65535)
			{
				ItemDef itemDef = FindItemDef(item.ItemId);
				if (itemDef != null && EquipmentRules.CanOccupySlot(itemDef, item.Slot))
				{
					list.Add(new ActiveZone925Frames.Record(checked((ushort)item.ItemId), item.Slot, RecordLevel925.Wire(item.ItemId, item.Level), 0u, (uint)Math.Max(0, item.LimitTime), (uint)Math.Max(0, item.PeriodStart), item.Posted, (ushort)Math.Clamp(item.Appearance, 0, 65535), item.Sockets, item.Grade));
				}
			}
		}
		return list;
	}

	private CharSummary BuildCharSummary(CharacterInfo ch, IReadOnlyList<UserItem> items, byte[] ranks, List<(int Cell, int ItemId, int Count)>? quickslot)
	{
		CharacterPreview characterPreview = CharacterPreviewProjection.Build(ch, items, FindItemDef);
		UserItem userItem = (from item in items.Where(delegate(UserItem item)
			{
				byte slot = item.Slot;
				return slot >= 14 && slot <= 16 && item.ItemId > 0;
			})
			orderby item.Slot
			select item).FirstOrDefault((UserItem item) => FindItemDef(item.ItemId)?.Type == 8);
		Log.Debug("character", "[char {0}] preview 0x0C nivel={1} equipo=[{2}]", ch.Id, ch.Level, string.Join(",", characterPreview.Equipment));
		ushort[] array = new ushort[6];
		if (quickslot != null)
		{
			foreach (var (num, num2, _) in quickslot)
			{
				if (num < 23 && InventoryEntitlementRules.IsPotionCellUnlocked(num, ch.PotionSlots))
				{
					array[num - 17] = (ushort)num2;
				}
			}
		}
		CharSummary charSummary = new CharSummary();
		charSummary.CharacterId = ch.Id;
		charSummary.Name = ch.Name;
		charSummary.Slot = ch.Slot;
		charSummary.Auth = ch.Auth;
		charSummary.RankGrade = ch.RankGrade;
		charSummary.TotalRank = ch.TotalRank;
		charSummary.ClassRank = ch.ClassRank;
		charSummary.Class = ch.Class;
		charSummary.Level = SanitizeCharLevel(ch.Level);
		charSummary.Exp = SanitizeCharExp(ch.Class, ch.Level, ch.Exp);
		charSummary.LevelPoint = ch.LevelPoint;
		charSummary.PotionSlots = ch.PotionSlots;
		charSummary.Win = (uint)Math.Max(0, ch.Win);
		charSummary.Lose = (uint)Math.Max(0, ch.Lose);
		charSummary.Draw = (uint)Math.Max(0, ch.Draw);
		charSummary.Stats = new ushort[10] { ch.Hit1, ch.Hit2, ch.Hit3, ch.Hit4, ch.Chit, ch.Hp, ch.Ap, ch.AttackSpeed, ch.Speed, ch.Maxcp };
		charSummary.StatExtensionExpiry = ch.StatExtensionExpiry;
		charSummary.Effects = ch.Effects;
		charSummary.Advance = ch.Advance;
		charSummary.StatBuff = ch.StatBuff;
		charSummary.StatBuffExpiry = ch.StatBuffExpiry;
		charSummary.Equip = characterPreview.Equipment;
		charSummary.Companion = ((userItem == null) ? null : new CharacterCompanionPreview
		{
			Slot = userItem.Slot,
			ItemId = checked((uint)userItem.ItemId),
			Level = userItem.Level,
			Serial = (uint)userItem.ItemSn,
			SerialType = userItem.SnType
		});
		charSummary.Enhance = characterPreview.Enhancement;
		charSummary.Quickslot = array;
		charSummary.ActiveEquipment = CharacterEquipment925Projection.Build(ch, items, quickslot ?? new List<(int, int, int)>(), FindItemDef);
		charSummary.StageRanks = ranks ?? Array.Empty<byte>();
		return charSummary;
	}

	private static byte SanitizeCharLevel(byte level)
	{
		if (level != 0)
		{
			return Math.Min(level, (byte)99);
		}
		return 1;
	}

	private uint SanitizeCharExp(byte cls, byte level, int exp)
	{
		uint num = (uint)Math.Max(0, exp);
		byte level2 = SanitizeCharLevel(level);
		int num2 = LevelUpThreshold(cls, level2);
		if (num2 <= 0)
		{
			return num;
		}
		if (num >= (uint)num2)
		{
			num = (uint)Math.Max(0, num2 - 1);
		}
		return num;
	}

	private bool IsActiveItemValid(CharacterInfo character, UserItem item)
	{
		ItemDef itemDef = FindItemDef(item.ItemId);
		if (itemDef == null || !EquipmentRules.CanOccupySlot(itemDef, item.Slot))
		{
			return false;
		}
		if (!EquipmentRules.CanPlace(itemDef, item.Slot, new EquipCharacter(character.Class, character.Level, character.Advance)))
		{
			Log.Debug("login", "[char {0}] equipo fuera de matriz se conserva: fila {1} item {2} slot {3} (clase {4} nivel {5})", character.Id, item.Id, item.ItemId, item.Slot, character.Class, character.Level);
		}
		return EquipmentRules.IsActiveSlotEntitled(item.Slot, character.PotionSlots);
	}

	public async Task<CharacterSelectStatus> SelectCharacterAsync(ClientSession s, int characterId)
	{
		if (!CharacterLifecycleRules.CanSelect(s.GameInfoId, s.ActiveCharId, characterId))
		{
			return CharacterSelectStatus.SystemError;
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(s.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			if (s.ActiveCharId != 0)
			{
				return CharacterSelectStatus.SystemError;
			}
			CharacterSelectResult characterSelectResult = await _db.SelectCharacterAsync(s.GameInfoId, characterId);
			if (characterSelectResult.Status != 0)
			{
				return characterSelectResult.Status;
			}
			CharacterInfo ch = characterSelectResult.Character;
			s.ActiveCharId = ch.Id;
			s.PreviewCharId = ch.Id;
			s.CharName = ch.Name;
			s.CharClass = ch.Class;
			s.CharLevel = (byte)((ch.Level == 0) ? 1 : ch.Level);
			s.CharExp = Math.Max(0, ch.Exp);
			s.CharWin = (uint)Math.Max(0, ch.Win);
			s.CharLose = (uint)Math.Max(0, ch.Lose);
			s.CharDraw = (uint)Math.Max(0, ch.Draw);
			s.CharLevelPoint = ch.LevelPoint;
			s.PotionSlotCount = ch.PotionSlots;
			s.Effects = ch.Effects;
			s.Advance = ch.Advance;
			s.Stats[0] = ch.Hit1;
			s.Stats[1] = ch.Hit2;
			s.Stats[2] = ch.Hit3;
			s.Stats[3] = ch.Hit4;
			s.Stats[4] = ch.Chit;
			s.Stats[5] = ch.Hp;
			s.Stats[6] = ch.Ap;
			s.Stats[7] = ch.AttackSpeed;
			s.Stats[8] = ch.Speed;
			s.Stats[9] = ch.Maxcp;
			InventoryHydration inventory = await HydrateInventoryAsync(s, ch, "character");
			s.StageRanks = await _db.LoadStageRanksAsync(ch.Id);
			await RefreshCharacterSelectIdentityAsync(s);
			Log.Ok("character", "[{0}] seleccionó el personaje '{1}' id={2} class={3} lvl={4} objetos={5} box={6}", s.Slot, ch.Name, ch.Id, ch.Class, ch.Level, inventory.ActiveItems, inventory.VisibleStorageItems + inventory.HiddenStorageItems);
			return CharacterSelectStatus.Success;
		}
		finally
		{
			gate.Release();
		}
	}

	public async Task<CharacterDeleteResult> DeleteCharacterAsync(ClientSession s, int characterId, string deleteKey)
	{
		ClientSession s2 = s;
		if (s2.GameInfoId <= 0 || characterId <= 0)
		{
			return CharacterDeleteResult.NotFound;
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(s2.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			CharacterDeleteOutcome characterDeleteOutcome = await _db.DeleteCharacterAsync(s2.GameInfoId, characterId, deleteKey);
			CharacterDeleteResult result = characterDeleteOutcome.Result;
			switch (result)
			{
			case CharacterDeleteResult.DeleteKeySent:
				return await CharacterDeleteKeyDelivery.CompleteAsync(characterDeleteOutcome, _characterDeleteNotifier, (string key) => _db.RevokeCharacterDeleteKeyAsync(s2.GameInfoId, characterId, key));
			default:
				return result;
			case CharacterDeleteResult.Success:
				await RefreshCharacterSelectIdentityAsync(s2);
				Log.Ok("character", "[{0}] excluiu char id={1}", s2.Slot, characterId);
				return result;
			}
		}
		finally
		{
			gate.Release();
		}
	}

	public async Task<BuddyNameChangeResult> ChangeBuddyNameAsync(ClientSession s, string buddyName)
	{
		if (!LegacyIdentity.IsValidBuddyName(buddyName))
		{
			return BuddyNameChangeResult.Failed;
		}
		await _buddyIdentityLock.WaitAsync();
		try
		{
			BuddyNameChangeResult buddyNameChangeResult = await _db.ChangeBuddyNameAsync(s.GameInfoId, buddyName);
			if (buddyNameChangeResult == BuddyNameChangeResult.Success)
			{
				s.BuddyName = buddyName;
				Log.Ok("character", "[{0}] nombre de contacto cambiado a '{1}'", s.Slot, buddyName);
			}
			return buddyNameChangeResult;
		}
		finally
		{
			_buddyIdentityLock.Release();
		}
	}

	public async Task MarkTutorialClearAsync(ClientSession s)
	{
		if (s.GameInfoId <= 0 || s.TutorialClear)
		{
			return;
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(s.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			if (!s.TutorialClear && await _db.MarkTutorialClearAsync(s.GameInfoId))
			{
				s.TutorialClear = true;
				Log.Ok("character", "[{0}] tutorial concluído", s.Slot);
			}
		}
		finally
		{
			gate.Release();
		}
	}

	public async Task RemoveSessionAsync(ClientSession s)
	{
		if (_sessions.TryRemove(s.Slot, out ClientSession _))
		{
			LeaveLadderQueue(s);
			LeaveField(s);
			LeaveChannel(s, notify: true);
			if (s.Authenticated)
			{
				Interlocked.Decrement(ref _currentUsers);
			}
			PublishServerStatus(online: true);
			await _db.CloseConnectionLogAsync(s.ConnectionLogId, s.DisconnectReason);
			Log.Info("world", "[{0}] sesión cerrada ('{1}') — {2}/{3} online", s.Slot, s.UserId, CurrentUsers, MaxUser);
		}
	}

	private BrokerLink.Stats GetStats()
	{
		return new BrokerLink.Stats(MaxUser, CurrentUsers, _cfg.MaxField, 0);
	}

	public async Task<uint?> DyeAsync(ClientSession session, Dye925Request request)
	{
		ClientSession session2 = session;
		if (session2.ActiveCharId <= 0 || !BoxCellHolds(session2, request.DyeCell, request.DyeId))
		{
			return null;
		}
		var (garmentId, rowId, num) = session2.ActiveCell(request.GarmentCell);
		if (garmentId == 0 || garmentId != request.GarmentId || rowId <= 0)
		{
			return null;
		}
		if (FindItemDef(request.DyeId)?.Type != 23)
		{
			return null;
		}
		ItemDef? itemDef = FindItemDef((num != 0) ? num : garmentId);
		if (itemDef == null || !itemDef.Dyeable)
		{
			return null;
		}
		uint color = DyeRules.Color(request.DyeId, request.Color);
		if (!(await UnderCharacterLockAsync(session2, () => _db.DyeEquippedItemAsync(session2.GameInfoId, session2.ActiveCharId, rowId, garmentId, StorageCell(session2, request.DyeCell, request.DyeId), color))))
		{
			return null;
		}
		session2.SetRowDye(rowId, color);
		return color;
	}

	public async Task<(byte Status, PendingEnchant? Pending)> PrepareEnchantAsync(ClientSession session, EnchantSelection selection)
	{
		if (!EnchantKindsMatch(selection))
		{
			return (Status: 7, Pending: null);
		}
		if (CoreCatalystRules.IsItemCore(selection.Catalyst.ItemId) || CoreCatalystRules.IsCreatureCore(selection.Catalyst.ItemId))
		{
			return await PrepareGuaranteedEnchantAsync(selection);
		}
		if (CreatureEnchantRules.IsCreatureStone(selection.Catalyst.ItemId))
		{
			return await PrepareCreatureEnchantAsync(session, selection);
		}
		int jewel;
		int jewel2;
		int jewel3;
		byte b = ValidateEnchantSelection(selection, EnchantConfig, out jewel, out jewel2, out jewel3);
		if (b != 0)
		{
			return (Status: b, Pending: null);
		}
		EnchantConfig config = EnchantConfig;
		double chance = config.SuccessChance(selection.Catalyst.ItemId, selection.TargetLevel, jewel, jewel2, jewel3, session.PuActive);
		byte result = (config.UseOriginalOutcomes ? EnchantRules.RollOriginal(config.OriginalOutcomeProbabilities(selection.Catalyst.ItemId, selection.TargetLevel, jewel, jewel2, jewel3, session.PuActive), NextOriginalRoll(), selection.TargetLevel) : EnchantRules.Roll(chance, config.DowngradeFactor(selection.TargetLevel), NextRoll(), NextRoll()));
		int newLevel = Math.Clamp(selection.TargetLevel + EnchantRules.Delta(result), 0, 20);
		uint[] array = await _db.LoadEnchantSerialsAsync(selection);
		if (array == null)
		{
			return (Status: 7, Pending: null);
		}
		return (Status: 0, Pending: new PendingEnchant(selection, result, newLevel, chance, config.Version, array, Guid.NewGuid().ToString("D")));
	}

	public async Task<EnchantCommitResult> CommitEnchantAsync(ClientSession session, PendingEnchant pending)
	{
		if (session.GameInfoId <= 0 || pending.Selection.UserId != session.GameInfoId)
		{
			return new EnchantCommitResult(Success: false);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			EnchantCommitResult result = await _db.CommitEnchantAsync(pending);
			if (!result.Success)
			{
				return result;
			}
			await session.ReplaceStorageAfterEnchantAsync(await _db.LoadStorageItemsAsync(session.GameInfoId));
			Log.Ok("enchant", "[{0}] commit op={1} alvo={2} item={3} catalizador={4} +{5}->+{6} result={7} chance={8:0.000}", session.Slot, pending.OperationId, pending.Selection.Target.RowId, pending.Selection.Target.ItemId, pending.Selection.Catalyst.ItemId, pending.Selection.TargetLevel, result.NewLevel, pending.Result, pending.Chance);
			RecordAchievement(session, AchievementCounterKey.Of(49), 1L);
			return result;
		}
		finally
		{
			gate.Release();
		}
	}

	private byte ValidateEnchantSelection(EnchantSelection selection, EnchantConfig config, out int jewel1, out int jewel2, out int jewel3)
	{
		jewel1 = (jewel2 = (jewel3 = 0));
		if (selection.UserId <= 0 || selection.Target.RowId <= 0 || !IsEnchantable(selection.Target.ItemId) || selection.TargetLevel >= 20)
		{
			return 6;
		}
		if (!config.TryGetCatalyzer(selection.Catalyst.ItemId, out var cat) || selection.Catalyst.RowId <= 0)
		{
			return 7;
		}
		if (selection.TargetLevel >= 15 && !config.HasHighLevel(selection.TargetLevel))
		{
			return 6;
		}
		if ((config.HasHighLevel(selection.TargetLevel) ? 14 : selection.TargetLevel) > cat.LevelCap)
		{
			return 8;
		}
		if (!CountJewels(selection.Materials, out jewel1, out jewel2, out jewel3))
		{
			return 7;
		}
		return 0;
	}

	private static bool CountJewels(IReadOnlyList<EnchantItemRef> materials, out int jewel1, out int jewel2, out int jewel3)
	{
		jewel1 = (jewel2 = (jewel3 = 0));
		foreach (EnchantItemRef material in materials)
		{
			if (material.RowId <= 0)
			{
				return false;
			}
			if (material.ItemId == 14001)
			{
				jewel1++;
				continue;
			}
			if (material.ItemId == 14002)
			{
				jewel2++;
				continue;
			}
			if (material.ItemId == 14003)
			{
				jewel3++;
				continue;
			}
			return false;
		}
		return true;
	}

	private async Task<(byte Status, PendingEnchant? Pending)> PrepareGuaranteedEnchantAsync(EnchantSelection selection)
	{
		if (selection.UserId <= 0 || selection.Target.RowId <= 0 || selection.Catalyst.RowId <= 0 || !IsEnchantable(selection.Target.ItemId))
		{
			return (Status: 6, Pending: null);
		}
		bool creature = RecordLevel925.IsCreature(selection.Target.ItemId);
		int? level = (creature ? CoreCatalystRules.CreatureLevel(selection.Catalyst.ItemId, selection.TargetLevel) : CoreCatalystRules.ItemLevel(selection.Catalyst.ItemId, selection.TargetLevel, selection.TargetGrade));
		if (!level.HasValue)
		{
			return (Status: 8, Pending: null);
		}
		int jewel;
		if (!creature)
		{
			int? num = level;
			jewel = 20;
			if (num > jewel)
			{
				return (Status: 6, Pending: null);
			}
		}
		if (!CountJewels(selection.Materials, out jewel, out var _, out var _))
		{
			return (Status: 7, Pending: null);
		}
		uint[] array = await _db.LoadEnchantSerialsAsync(selection);
		if (array == null)
		{
			return (Status: 7, Pending: null);
		}
		long? minExp = (creature ? CellLevelExp(selection.Target.ItemId - 8000, (byte)level.Value) : null);
		return (Status: 0, Pending: new PendingEnchant(selection, 0, level.Value, 1.0, EnchantConfig.Version, array, Guid.NewGuid().ToString("D"), minExp));
	}

	private async Task<(byte Status, PendingEnchant? Pending)> PrepareCreatureEnchantAsync(ClientSession session, EnchantSelection selection)
	{
		EnchantConfig config = EnchantConfig;
		if (selection.UserId <= 0 || selection.Target.RowId <= 0 || selection.Catalyst.RowId <= 0 || !RecordLevel925.IsCreature(selection.Target.ItemId) || !IsEnchantable(selection.Target.ItemId))
		{
			return (Status: 6, Pending: null);
		}
		if (!config.TryGetCatalyzer(selection.Catalyst.ItemId, out var cat))
		{
			return (Status: 7, Pending: null);
		}
		int num = Math.Max(selection.TargetLevel, 1);
		if (num >= 99 || num > cat.LevelCap)
		{
			return (Status: 8, Pending: null);
		}
		if (!CreatureEnchantRules.TryCountJewels(selection.Materials, out var protectors, out var bloodStains))
		{
			return (Status: 7, Pending: null);
		}
		double chance = config.CreatureSuccessChance(selection.Catalyst.ItemId, num, protectors, session.PuActive, bloodStains);
		bool success = NextRoll() < chance;
		int newLevel = CreatureEnchantRules.NewLevel(num, success);
		uint[] array = await _db.LoadEnchantSerialsAsync(selection);
		if (array == null)
		{
			return (Status: 7, Pending: null);
		}
		long? minExp = (success ? CellLevelExp(selection.Target.ItemId - 8000, (byte)newLevel) : null);
		return (Status: 0, Pending: new PendingEnchant(selection, (!success) ? ((byte)1) : ((byte)0), newLevel, chance, config.Version, array, Guid.NewGuid().ToString("D"), minExp));
	}

	private bool IsEnchantable(int itemId)
	{
		if (_itemDefs.TryGetValue(itemId, out ItemDef value))
		{
			return value.Enchantable;
		}
		return false;
	}

	private bool EnchantKindsMatch(EnchantSelection selection)
	{
		if (!_itemDefs.TryGetValue(selection.Target.ItemId, out ItemDef value) || !_itemDefs.TryGetValue(selection.Catalyst.ItemId, out ItemDef value2) || !EnchantRules.FitsTarget(value2.EnchantTarget, value.Type))
		{
			return false;
		}
		foreach (EnchantItemRef material in selection.Materials)
		{
			if (!_itemDefs.TryGetValue(material.ItemId, out ItemDef value3) || !EnchantRules.MaterialFits(value3.EnchantTarget, value.Type))
			{
				return false;
			}
		}
		return true;
	}

	private static double NextRoll()
	{
		return (double)RandomNumberGenerator.GetInt32(16777216) / 16777216.0;
	}

	private static float NextOriginalRoll()
	{
		return EnchantRules.OriginalRollValue(RandomNumberGenerator.GetInt32(32768));
	}

	public async Task<EntitlementPurchaseResult> PurchaseEntitlementAsync(ClientSession session, InventoryEntitlement entitlement, byte paymentType, ushort paymentValue)
	{
		CharacterPayment payment = BuildCharacterPayment(session, paymentType, paymentValue);
		if (session.GameInfoId <= 0 || session.ActiveCharId <= 0 || payment == null)
		{
			return new EntitlementPurchaseResult(EntitlementPurchaseStatus.Failed, 0, 0, 0);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		checked
		{
			try
			{
				EntitlementPurchaseResult result = await _db.PurchaseEntitlementAsync(session.GameInfoId, session.UserId, session.ActiveCharId, entitlement, payment);
				if (result.Status != 0)
				{
					return result;
				}
				if (payment.UsesCoupon)
				{
					session.ClearBoxCell((byte)payment.Slot);
				}
				session.Gold = (uint)result.Gold;
				session.Cash = (uint)result.Cash;
				if (entitlement == InventoryEntitlement.Bag)
				{
					session.BagCount = result.Value;
				}
				else
				{
					session.CharacterSlotCount = result.Value;
				}
				session.LoginCharList = await BuildLoginCharListAsync(session);
				NotifyRandomPresents(session, result.Presents);
				Log.Ok("shop", "[{0}] comprou {1}; valor={2} cash={3} pagamento={4}", session.Slot, entitlement, result.Value, result.Cash, payment.UsesCoupon ? $"coupon:{payment.ItemId}" : "cash");
				return result;
			}
			finally
			{
				gate.Release();
			}
		}
	}

	public async Task<PotionSlotPurchaseResult> PurchasePotionSlotAsync(ClientSession session)
	{
		if (session.GameInfoId <= 0 || session.ActiveCharId <= 0)
		{
			return new PotionSlotPurchaseResult(EntitlementPurchaseStatus.Failed, 0, 0, 0);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		checked
		{
			try
			{
				PotionSlotPurchaseResult result = await _db.PurchasePotionSlotAsync(session.GameInfoId, session.UserId, session.ActiveCharId);
				if (result.Status != 0)
				{
					return result;
				}
				session.Gold = (uint)result.Gold;
				session.Cash = (uint)result.Cash;
				session.PotionSlotCount = result.PotionSlots;
				session.LoginCharList = await BuildLoginCharListAsync(session);
				NotifyRandomPresents(session, result.Presents);
				Log.Ok("shop", "[{0}] comprou potion slot; slots={1} gold={2} cash={3}", session.Slot, result.PotionSlots, result.Gold, result.Cash);
				return result;
			}
			finally
			{
				gate.Release();
			}
		}
	}

	public async Task<StageRankClearResult> PurchaseStageRankClearAsync(ClientSession session)
	{
		if (session.GameInfoId <= 0 || session.ActiveCharId <= 0)
		{
			return new StageRankClearResult(StageEntitlementStatus.Failed);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		checked
		{
			try
			{
				StageRankClearResult result = await _db.PurchaseStageRankClearAsync(session.GameInfoId, session.UserId, session.ActiveCharId);
				if (result.Status != 0)
				{
					return result;
				}
				session.Gold = (uint)result.Gold;
				session.Cash = (uint)result.Cash;
				ClientSession clientSession = session;
				clientSession.StageRanks = await _db.LoadStageRanksAsync(session.ActiveCharId);
				clientSession = session;
				clientSession.LoginCharList = await BuildLoginCharListAsync(session);
				NotifyRandomPresents(session, result.Presents);
				Log.Ok("shop", "[{0}] limpió ranks de stage del char={1}; cash={2}", session.Slot, session.ActiveCharId, result.Cash);
				return result;
			}
			finally
			{
				gate.Release();
			}
		}
	}

	public async Task<StageLevelFreeResult> UseStageLevelFreeItemAsync(ClientSession session, byte cell, int itemId)
	{
		ClientSession session2 = session;
		if (itemId != 10014 || !BoxCellHolds(session2, cell, itemId))
		{
			return new StageLevelFreeResult(StageEntitlementStatus.Failed);
		}
		StageLevelFreeResult stageLevelFreeResult = await UnderCharacterLockAsync(session2, () => _db.UseStageLevelFreeItemAsync(session2.GameInfoId, StorageCell(session2, cell, itemId)));
		if (stageLevelFreeResult.Status == StageEntitlementStatus.Success)
		{
			session2.StageLevelFreeMarker = stageLevelFreeResult.MinuteMarker;
		}
		return stageLevelFreeResult;
	}

	public async Task<StageLevelFreeResult> PurchaseStageLevelFreeAsync(ClientSession session)
	{
		if (session.GameInfoId <= 0 || session.ActiveCharId <= 0)
		{
			return new StageLevelFreeResult(StageEntitlementStatus.Failed);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		checked
		{
			try
			{
				StageLevelFreeResult stageLevelFreeResult = await _db.PurchaseStageLevelFreeAsync(session.GameInfoId, session.UserId, session.ActiveCharId);
				if (stageLevelFreeResult.Status != 0)
				{
					return stageLevelFreeResult;
				}
				session.Gold = (uint)stageLevelFreeResult.Gold;
				session.Cash = (uint)stageLevelFreeResult.Cash;
				session.StageLevelFreeMarker = stageLevelFreeResult.MinuteMarker;
				NotifyRandomPresents(session, stageLevelFreeResult.Presents);
				Log.Ok("shop", "[{0}] comprou Stage Level Free; marcador={1} cash={2}", session.Slot, stageLevelFreeResult.MinuteMarker, stageLevelFreeResult.Cash);
				return stageLevelFreeResult;
			}
			finally
			{
				gate.Release();
			}
		}
	}

	public int SaleEventPrice(ItemDef item, int price)
	{
		SaleEventConfig saleEvent = SaleEvent;
		if (!saleEvent.Switch.IsOn(DateTime.Now) || !EventBlock2Rules.SaleApplies(saleEvent, item.Shop, item.Type))
		{
			return price;
		}
		return EventBlock2Rules.SalePrice(price, saleEvent.Percent);
	}

	public int? SpecialDiscountPrice(int itemId, bool paysGold)
	{
		if (!SpecialDiscount.Switch.IsOn(DateTime.Now) || _eventRulesCatalog == null)
		{
			return null;
		}
		return EventBlock2Rules.SpecialPrice(_eventRulesCatalog.SpecialDiscounts, itemId, paysGold);
	}

	public async Task<int> RollGoldLotteryAsync(ClientSession session)
	{
		GoldLotteryConfig config = GoldLottery;
		if (!config.Switch.IsOn(DateTime.Now) || config.Gold <= 0 || session.GameInfoId <= 0)
		{
			return 0;
		}
		if (!EventBlock2Rules.WinsGold(config, Random.Shared.Next(100)))
		{
			return 0;
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			long? num = await _db.AddEventGoldAsync(session.GameInfoId, config.Gold);
			if (!num.HasValue)
			{
				return 0;
			}
			session.Gold = (uint)Math.Clamp(num.Value, 0L, 4294967295L);
		}
		finally
		{
			gate.Release();
		}
		Log.Ok("event", "[{0}] {1} ganó {2} de oro en el sorteo", session.Slot, session.CharName, config.Gold);
		return config.Gold;
	}

	public async Task SettleCashReturnIfDueAsync()
	{
		CashReturnConfig config = CashReturn;
		if (!EventBlock3Rules.CashReturnDue(config, DateTime.Now) || _cashReturnSettled == config.Cycle)
		{
			return;
		}
		await _cashReturnSettleGate.WaitAsync();
		try
		{
			if (_cashReturnSettled == config.Cycle)
			{
				return;
			}
			IReadOnlyList<CashReturnWinner> readOnlyList = await _db.SettleCashReturnAsync(config);
			if (readOnlyList == null)
			{
				return;
			}
			_cashReturnSettled = config.Cycle;
			foreach (CashReturnWinner winner in readOnlyList)
			{
				Log.Ok("event", "devolución de cash {0}: puesto {1} {2} gastó {3}, recupera {4}", config.Cycle, winner.Place, winner.Name, winner.Spent, winner.Refund);
				foreach (ClientSession item in Sessions.Where((ClientSession s) => s.GameInfoId == winner.UserId && s.Authenticated))
				{
					item.RefreshWallet925();
				}
			}
		}
		finally
		{
			_cashReturnSettleGate.Release();
		}
	}

	public void BroadcastNthPurchase(ClientSession winner, long count)
	{
		byte[] plaintext = EventBlock3Frames925.NthNotice(winner.CharName, count);
		foreach (ClientSession session in Sessions)
		{
			if (session != winner && session.Authenticated && session.SlotActive)
			{
				session.SendEncryptedFrame(plaintext);
			}
		}
	}

	public async Task<(byte Result, uint UsedAt, int Earned, uint Total)> UseRandomPointCubeAsync(ClientSession session, ItemCellRequest request)
	{
		ClientSession session2 = session;
		if (request.ItemId != 10099 || session2.GameInfoId <= 0 || !BoxCellHolds(session2, request.Cell, request.ItemId))
		{
			return (Result: 1, UsedAt: 0u, Earned: 0, Total: 0u);
		}
		int earned = RandomPointCubeRules.Roll(RCashBagRules.SecureUnit);
		ConsumeResult consumeResult = await UnderCharacterLockAsync(session2, () => _db.RedeemEventPointBagAsync(session2.GameInfoId, StorageCell(session2, request.Cell, request.ItemId), earned));
		if (!consumeResult.Success)
		{
			return (Result: 1, UsedAt: 0u, Earned: 0, Total: 0u);
		}
		Log.Ok("shop", "[{0}] Random Point Cube casilla {1}: +{2} puntos de evento, saldo {3}; cubo consumido", session2.Slot, request.Cell, earned, consumeResult.Value);
		return (Result: 0, UsedAt: checked((uint)StageLevelFreePolicy.CurrentMinuteMarker(DateTime.Now)), Earned: earned, Total: consumeResult.Value);
	}

	public async Task<(ConsumeResult Result, int Earned)> RedeemEventPointBagAsync(ClientSession session, byte cell, int itemId)
	{
		ClientSession session2 = session;
		if (!EventPointBagRules.Max(itemId).HasValue || !BoxCellHolds(session2, cell, itemId))
		{
			return default((ConsumeResult, int));
		}
		int earned = EventPointBagRules.Roll(itemId, RCashBagRules.SecureUnit);
		return (Result: await UnderCharacterLockAsync(session2, () => _db.RedeemEventPointBagAsync(session2.GameInfoId, StorageCell(session2, cell, itemId), earned)), Earned: earned);
	}

	public async Task<EventShopResult> BuyEventShopItemAsync(ClientSession session, int itemId)
	{
		ClientSession session2 = session;
		ItemDef item = FindItemDef(itemId);
		if (session2.GameInfoId <= 0 || item == null || !EventShopRules.IsListed(item.EventPointPrice) || EventShopRules.RoutesToCounter(item.EnchantTarget))
		{
			return new EventShopResult(StorageMutationStatus.Failed);
		}
		return await UnderCharacterLockAsync(session2, async delegate
		{
			StorageGrant[] array = PlanStorageGrants(session2, new global::_003C_003Ez__ReadOnlySingleElementList<int>(itemId));
			if (array == null)
			{
				return new EventShopResult(StorageMutationStatus.NoSpace);
			}
			int cell = array[0].Cell.Value;
			(int, int) tuple = ShopDurationRules.Expiry(item.Type, item.EventDays, StageLevelFreePolicy.CurrentMinuteMarker(DateTime.Now));
			int limit = tuple.Item1;
			int start = tuple.Item2;
			EventShopResult result = await _db.BuyEventShopItemAsync(new EventShopCommand(session2.GameInfoId, itemId, item.EventPointPrice, cell, limit, start));
			if (result.Status == StorageMutationStatus.Success)
			{
				session2.ApplyStorageGrant(itemId, cell, RecordLevel925.InitialLevel(itemId), result.RowId);
				session2.SetBoxLimitTime(result.RowId, limit, start);
				Log.Ok("shop", "[{0}] tienda de evento: objeto {1} en casilla {2}, saldo {3}", session2.Slot, itemId, cell, result.Balance);
			}
			return result;
		});
	}

	public async Task<EventShopResult> BuyClanShopItemAsync(ClientSession session, int itemId)
	{
		ClientSession session2 = session;
		ItemDef item = FindItemDef(itemId);
		if (session2.GameInfoId <= 0 || item == null || !ClanShopRules.IsListed(item.ClanPointPrice))
		{
			return new EventShopResult(StorageMutationStatus.Failed);
		}
		return await UnderCharacterLockAsync(session2, async delegate
		{
			StorageGrant[] array = PlanStorageGrants(session2, new global::_003C_003Ez__ReadOnlySingleElementList<int>(itemId));
			if (array == null)
			{
				return new EventShopResult(StorageMutationStatus.NoSpace);
			}
			int cell = array[0].Cell.Value;
			(int, int) tuple = ShopDurationRules.Expiry(item.Type, item.ClanDays, StageLevelFreePolicy.CurrentMinuteMarker(DateTime.Now));
			int limit = tuple.Item1;
			int start = tuple.Item2;
			EventShopResult result = await _db.BuyClanShopItemAsync(new EventShopCommand(session2.GameInfoId, itemId, item.ClanPointPrice, cell, limit, start));
			if (result.Status == StorageMutationStatus.Success)
			{
				session2.ApplyStorageGrant(itemId, cell, RecordLevel925.InitialLevel(itemId), result.RowId);
				session2.SetBoxLimitTime(result.RowId, limit, start);
				Log.Ok("shop", "[{0}] tienda de clan: objeto {1} en casilla {2}, puntos de clan {3}", session2.Slot, itemId, cell, result.Balance);
			}
			return result;
		});
	}

	public async Task<EventShopResult> BuyEventLuckyKeyAsync(ClientSession session, int itemId)
	{
		ClientSession session2 = session;
		ItemDef item = FindItemDef(itemId);
		if (session2.GameInfoId <= 0 || itemId != 10195 || item == null || !EventShopRules.IsListed(item.EventPointPrice) || !EventShopRules.RoutesToCounter(item.EnchantTarget))
		{
			return new EventShopResult(StorageMutationStatus.Failed);
		}
		EventShopResult result = await UnderCharacterLockAsync(session2, () => _db.BuyEventLuckyKeyAsync(session2.GameInfoId, item.EventPointPrice));
		if (result.Status == StorageMutationStatus.Success)
		{
			session2.LuckyKeys = result.Keys;
		}
		return result;
	}

	public int ScheduleExpPercent(DateTime now)
	{
		return HotTimeConfig.BonusPercent(HotTimeMultipliers(now).Exp);
	}

	public int ScheduleGoldPercent(DateTime now)
	{
		return HotTimeConfig.BonusPercent(HotTimeMultipliers(now).Gold);
	}

	private LetterEventConfig? ApplySchedule(LetterEventConfig? fileConfig)
	{
		EventScheduleConfig eventSchedule = EventSchedule;
		if (!EventScheduleRules.IsScheduled(eventSchedule, "letras"))
		{
			return fileConfig;
		}
		ScheduleWindow scheduleWindow = EventScheduleRules.Open(eventSchedule, "letras", DateTime.Now);
		if (scheduleWindow == null)
		{
			if (!(fileConfig == null))
			{
				return fileConfig with
				{
					Active = false
				};
			}
			return null;
		}
		LetterEventConfig letterEventConfig = ((scheduleWindow.File == null) ? fileConfig : LetterPreset(scheduleWindow.File));
		if (!(letterEventConfig == null))
		{
			return letterEventConfig with
			{
				Active = true
			};
		}
		return null;
	}

	private ChristmasEventConfig? ApplySchedule(ChristmasEventConfig? fileConfig)
	{
		EventScheduleConfig eventSchedule = EventSchedule;
		if (!EventScheduleRules.IsScheduled(eventSchedule, "criatura"))
		{
			return fileConfig;
		}
		ScheduleWindow scheduleWindow = EventScheduleRules.Open(eventSchedule, "criatura", DateTime.Now);
		if (scheduleWindow == null)
		{
			if (!(fileConfig == null))
			{
				return fileConfig with
				{
					Active = false
				};
			}
			return null;
		}
		ChristmasEventConfig christmasEventConfig = ((scheduleWindow.File == null) ? fileConfig : ChristmasPreset(scheduleWindow.File));
		if (!(christmasEventConfig == null))
		{
			return christmasEventConfig with
			{
				Active = true
			};
		}
		return null;
	}

	private LetterEventConfig? LetterPreset(string relative)
	{
		string text = PresetPath(relative);
		if (text == null)
		{
			return null;
		}
		lock (_letterEventLock)
		{
			if (!_letterPresets.TryGetValue(text, out LetterEventFile value))
			{
				value = (_letterPresets[text] = new LetterEventFile(text));
			}
			value.Reload();
			return value.Current;
		}
	}

	private ChristmasEventConfig? ChristmasPreset(string relative)
	{
		string text = PresetPath(relative);
		if (text == null)
		{
			return null;
		}
		lock (_christmasEventLock)
		{
			if (!_christmasPresets.TryGetValue(text, out ChristmasEventFile value))
			{
				value = (_christmasPresets[text] = new ChristmasEventFile(text));
			}
			value.Reload();
			return value.Current;
		}
	}

	private string? PresetPath(string relative)
	{
		string fullPath = Path.GetFullPath(ConfigDirectory());
		string fullPath2 = Path.GetFullPath(Path.Combine(fullPath, relative));
		ReadOnlySpan<char> readOnlySpan = fullPath;
		char reference = Path.DirectorySeparatorChar;
		if (fullPath2.StartsWith(string.Concat(readOnlySpan, new ReadOnlySpan<char>(ref reference)), StringComparison.OrdinalIgnoreCase))
		{
			return fullPath2;
		}
		Log.Warn("event", "horario: '{0}' queda fuera de la carpeta de config, se ignora", relative);
		return null;
	}

	private string? CurrentLetterAlphabetKey()
	{
		LetterEventConfig letterEvent = LetterEvent;
		if ((object)letterEvent == null || !letterEvent.Active)
		{
			return null;
		}
		EventScheduleConfig eventSchedule = EventSchedule;
		ScheduleWindow scheduleWindow = (EventScheduleRules.IsScheduled(eventSchedule, "letras") ? EventScheduleRules.Open(eventSchedule, "letras", DateTime.Now) : null);
		return LetterAlphabetKey.Of(letterEvent, scheduleWindow?.File, scheduleWindow?.From?.Year);
	}

	private async Task CheckLetterAlphabetAsync()
	{
		string key = CurrentLetterAlphabetKey();
		if (key == null)
		{
			return;
		}
		var (flag, text) = await _db.LoadLetterAlphabetAsync();
		if (!flag || text == key)
		{
			return;
		}
		if (text == null)
		{
			if (await _db.ChangeLetterAlphabetAsync("", key, resetAccounts: false) >= 0)
			{
				Log.Ok("event", "alfabeto en juego registrado: {0}", key);
			}
			return;
		}
		int num = await _db.ChangeLetterAlphabetAsync(text, key, resetAccounts: true);
		if (num < 0)
		{
			return;
		}
		Log.Ok("event", "alfabeto nuevo ({0}): letras y puntos a cero ({1} cuenta(s) con datos, respaldadas en letter_event_backup)", key, num);
		foreach (ClientSession session in Sessions)
		{
			if (session.Authenticated && session.SlotActive && session.Status != 3)
			{
				await session.ResendLetterReset925Async();
			}
		}
	}

	private void StartEventSchedule(CancellationToken cancellationToken)
	{
		_scheduleSignature = ScheduleSignature(DateTime.Now);
		Task.Run(() => EventScheduleLoopAsync(cancellationToken));
	}

	public int BroadcastNotice(string text, string sender = "RiXGames", bool popup = false)
	{
		byte[] payload = LobbyFrames.Notice(ScheduleNotices.ChatLine(sender, text));
		byte[] array = (popup ? EffectFrames925.ServerPopup(ScheduleNotices.ChatLine(sender, text, 250)) : null);
		int num = 0;
		foreach (ClientSession session in Sessions)
		{
			if (session.Authenticated && session.SlotActive)
			{
				session.SendLobby(payload);
				if (array != null && NoticePopupAllowed(session))
				{
					session.SendEncryptedFrame(array);
				}
				num++;
			}
		}
		return num;
	}

	private bool NoticePopupAllowed(ClientSession session)
	{
		if (session.ChannelSlot == byte.MaxValue)
		{
			return false;
		}
		PlayerRec playerRec = GetField(session.FieldId)?.FindRec(session);
		bool flag = playerRec == null;
		if (!flag)
		{
			byte state = playerRec.State;
			bool flag2 = (uint)(state - 1) <= 1u;
			flag = flag2;
		}
		if (!flag)
		{
			return playerRec.Dead;
		}
		return true;
	}

	private string ScheduleSignature(DateTime now)
	{
		var (value, value2) = HotTimeMultipliers(now);
		return $"letras={LetterEventActive}|criatura={ChristmasEvent?.Active ?? false}|criaturaRonda={RoundCreatureEvent?.Active ?? false}|exp={value:0.##}|oro={value2:0.##}|{EventSwitchSignature(now)}";
	}

	private static string SwitchPart(string signature)
	{
		string[] array = signature.Split('|', 6);
		if (array.Length != 6)
		{
			return "";
		}
		return array[5];
	}

	private async Task EventScheduleLoopAsync(CancellationToken cancellationToken)
	{
		try
		{
			await CheckLetterAlphabetAsync();
		}
		catch (Exception ex)
		{
			Log.Warn("event", "alfabeto: {0}", ex.Message);
		}
		while (!cancellationToken.IsCancellationRequested)
		{
			try
			{
				await Task.Delay(TimeSpan.FromSeconds(15L), cancellationToken);
				await CheckLetterAlphabetAsync();
				foreach (ClientSession session2 in Sessions)
				{
					if (session2.Enchant20Pending && session2.Status != 3)
					{
						await session2.FlushEnchant20Async();
					}
				}
				string text = ScheduleSignature(DateTime.Now);
				if (text == _scheduleSignature)
				{
					continue;
				}
				bool lettersChanged = !text.StartsWith(_scheduleSignature.Split('|')[0] + "|", StringComparison.Ordinal);
				bool switchesChanged = SwitchPart(text) != SwitchPart(_scheduleSignature);
				_scheduleSignature = text;
				Log.Ok("event", "horario: {0}", text.Replace('|', ' '));
				if (!lettersChanged && !switchesChanged)
				{
					continue;
				}
				bool hotTime = HotTimeActive(DateTime.Now);
				foreach (ClientSession session in Sessions)
				{
					if (!session.Authenticated || !session.SlotActive)
					{
						continue;
					}
					if (session.Status == 3)
					{
						if (switchesChanged)
						{
							session.MarkEnchant20Pending();
						}
						continue;
					}
					if (lettersChanged)
					{
						await session.ResendLetterEvent925Async();
					}
					else
					{
						session.ResendEventSwitches925(hotTime);
					}
					if (lettersChanged && switchesChanged)
					{
						session.SendEncryptedFrame(EventSwitchFrames925.HotTime(hotTime));
					}
					if (switchesChanged)
					{
						await session.SendEventBlock2Async(lobbyEntry: false);
					}
					if (switchesChanged)
					{
						await session.SendEventBlock3Async(lobbyEntry: false);
					}
				}
			}
			catch (OperationCanceledException)
			{
				break;
			}
			catch (Exception ex3)
			{
				Log.Warn("event", "horario: {0}", ex3.Message);
			}
		}
	}

	private T EventSwitchConfig<T>(ref EventSwitchFile<T>? file, Func<string, EventSwitchFile<T>> create, T off)
	{
		lock (_eventSwitchLock)
		{
			if (file == null)
			{
				file = create(ConfigDirectory());
			}
			file.Reload();
			return file.Current;
		}
	}

	public bool HotTimeActive(DateTime now)
	{
		return HotTime.Switch.IsOn(now);
	}

	public (double Exp, double Gold) HotTimeMultipliers(DateTime now)
	{
		HotTimeConfig hotTime = HotTime;
		if (!hotTime.Switch.IsOn(now))
		{
			return (Exp: 1.0, Gold: 1.0);
		}
		return (Exp: hotTime.Exp, Gold: hotTime.Gold);
	}

	public bool OnePlusOneApplies(int itemId, bool payGold = false)
	{
		OnePlusOneConfig onePlusOne = OnePlusOne;
		if (!onePlusOne.Switch.IsOn(DateTime.Now))
		{
			return false;
		}
		byte valueOrDefault = EventPercentages.OnePlusOneCategory.GetValueOrDefault();
		if (valueOrDefault != 2 && (uint)valueOrDefault != (payGold ? 1u : 0u))
		{
			return false;
		}
		ItemDef itemDef = FindItemDef(itemId);
		if (itemDef != null)
		{
			return EventSwitchRules.OnePlusOneApplies(onePlusOne, itemId, (byte)(payGold ? 2 : itemDef.Shop), itemDef.Type, itemDef.EnchantTarget);
		}
		return false;
	}

	public EventConfigFlags CurrentEventFlags()
	{
		DateTime now = DateTime.Now;
		return new EventConfigFlags(LetterEventActive, OnePlusOne.Switch.IsOn(now), Referrer.Switch.IsOn(now), KillCountEvent.IsOn(now), EventTicketEvent.IsOn(now), SuperModeEvent.IsOn(now), PlayReward.Switch.IsOn(now));
	}

	private string EventSwitchSignature(DateTime now)
	{
		EventConfigFlags eventConfigFlags = CurrentEventFlags();
		return $"super={eventConfigFlags.SuperMode}|hot={HotTimeActive(now)}|unoMasUno={eventConfigFlags.OnePlusOne}|kill={eventConfigFlags.KillCount}|ticket={eventConfigFlags.EventTicket}|recomendador={eventConfigFlags.Referrer}|playReward={eventConfigFlags.PlayReward}|descuentoEspecial={SpecialDiscount.Switch.IsOn(now)}|descuentoHorario={SaleEvent.Switch.IsOn(now)}|encantar20={Enchant20.Switch.IsOn(now)}";
	}

	public async Task<byte> RegisterReferrerAsync(ClientSession session, string name)
	{
		ReferrerConfig config = Referrer;
		byte? b = EventSwitchRules.PreCheck(config, DateTime.Now, name, session.CharName, session.CharLevel);
		if (b.HasValue)
		{
			return b.GetValueOrDefault();
		}
		if (session.GameInfoId <= 0)
		{
			return 2;
		}
		ReferralStatus referralStatus = await _db.RegisterReferralAsync(session.GameInfoId, name, config.NewcomerGifts, config.ReferrerGifts);
		byte result = referralStatus switch
		{
			ReferralStatus.Registered => 0, 
			ReferralStatus.NoSuchCharacter => 3, 
			ReferralStatus.Yourself => 4, 
			ReferralStatus.AlreadyRegistered => 5, 
			_ => 2, 
		};
		if (referralStatus == ReferralStatus.Registered)
		{
			Log.Ok("event", "[{0}] {1} registró a {2} como recomendador: {3} regalo(s) para cada uno", session.Slot, session.CharName, name, config.NewcomerGifts.Count + "/" + config.ReferrerGifts.Count);
		}
		else
		{
			Log.Info("event", "[{0}] registro de recomendador '{1}' rechazado: {2}", session.Slot, name, referralStatus);
		}
		return result;
	}

	private void LoadGachaCatalog()
	{
		_gachaCatalog = GachaCatalog925Loader.TryLoad();
		Log.Ok("gacha", "catálogo de la ruleta: {0} objetos ({1} en el grupo 0)", _gachaCatalog.Count, _gachaCatalog.Count((GachaItem item) => item.Group == 0));
	}

	private GachaItem? OfferedGachaItem(int itemId, byte characterClass)
	{
		foreach (GachaItem item in _gachaCatalog)
		{
			if (item.ItemId == itemId && GachaRules.IsOffered(item, characterClass) && FindItemDef(itemId) != null)
			{
				return item;
			}
		}
		return null;
	}

	private int[] PickGachaFillers(int chosen, byte characterClass)
	{
		return GachaRules.PickFillers((from item in _gachaCatalog
			where GachaRules.IsOffered(item, characterClass) && FindItemDef(item.ItemId) != null
			select item.ItemId).ToList(), chosen, RCashBagRules.SecureUnit);
	}

	public async Task<GachaOutcome> PreviewGachaAsync(ClientSession session, int chosen)
	{
		ClientSession session2 = session;
		if (session2.GameInfoId <= 0 || !OfferedGachaItem(chosen, session2.CharClass).HasValue)
		{
			return new GachaOutcome(1);
		}
		int[] fillers = PickGachaFillers(chosen, session2.CharClass);
		GachaChargeStatus gachaChargeStatus = await UnderCharacterLockAsync(session2, () => _db.SpinGachaAsync(new GachaSpin(session2.GameInfoId, session2.UserId, GachaPayment.Gold, Config.Gacha.PreviewGold)));
		if (gachaChargeStatus != 0)
		{
			return new GachaOutcome((byte)((gachaChargeStatus != GachaChargeStatus.NoMoney) ? 1 : 2));
		}
		uint previewGold = (uint)Config.Gacha.PreviewGold;
		session2.Gold = ((session2.Gold >= previewGold) ? (session2.Gold - previewGold) : 0u);
		session2.Gacha = new GachaRound(chosen, fillers);
		return new GachaOutcome(0, 0, fillers);
	}

	public async Task<GachaOutcome> DrawGachaAsync(ClientSession session, GachaDrawRequest request)
	{
		ClientSession session2 = session;
		int chosenItemId = request.ChosenItemId;
		GachaItem? gachaItem = OfferedGachaItem(chosenItemId, session2.CharClass);
		if (session2.GameInfoId <= 0 || !gachaItem.HasValue)
		{
			return new GachaOutcome(1);
		}
		GachaRound gacha = session2.Gacha;
		int prize;
		GachaRound next;
		if (request.Redraw)
		{
			if (gacha == null || gacha.Chosen != chosenItemId || gacha.FirstPrize == 0 || gacha.Redrawn)
			{
				return new GachaOutcome(1);
			}
			List<int> list = new List<int> { chosenItemId };
			list.AddRange(gacha.Fillers);
			list.Remove(gacha.FirstPrize);
			prize = GachaRules.RollPrize(chosenItemId, list, RCashBagRules.SecureUnit);
			next = gacha with
			{
				Redrawn = true
			};
		}
		else
		{
			int[] array = ((gacha != null && gacha.Chosen == chosenItemId && gacha.FirstPrize == 0) ? gacha.Fillers : PickGachaFillers(chosenItemId, session2.CharClass));
			List<int> list2 = new List<int> { chosenItemId };
			list2.AddRange(array);
			prize = GachaRules.RollPrize(chosenItemId, list2, RCashBagRules.SecureUnit);
			next = new GachaRound(chosenItemId, array, prize);
		}
		GachaPayment payment = (request.UseTicket ? (request.Redraw ? GachaPayment.Ticket2nd : GachaPayment.Ticket1st) : GachaPayment.Cash);
		int price = ((!request.UseTicket) ? (request.Redraw ? Config.Gacha.RedrawCash : Config.Gacha.DrawCash) : 0);
		int limitDays = _gachaCatalog.FirstOrDefault((GachaItem item) => item.ItemId == prize && item.Group == 0).LimitDays;
		GachaChargeStatus gachaChargeStatus = await UnderCharacterLockAsync(session2, () => _db.SpinGachaAsync(new GachaSpin(session2.GameInfoId, session2.UserId, payment, price, prize, limitDays)));
		if (gachaChargeStatus != 0)
		{
			return new GachaOutcome((byte)((gachaChargeStatus != GachaChargeStatus.NoMoney) ? 1 : 3));
		}
		session2.Gacha = next;
		return new GachaOutcome(0, prize, next.Fillers);
	}

	public async Task<GachaTickets?> RedeemGachaTicketAsync(ClientSession session, byte cell, int itemId)
	{
		ClientSession session2 = session;
		if (session2.GameInfoId > 0 && BoxCellHolds(session2, cell, itemId))
		{
			(bool, int)? tuple = GachaRules.Ticket(itemId);
			if (tuple.HasValue)
			{
				(bool Second, int Amount) ticket = tuple.GetValueOrDefault();
				GachaTickets? result = await UnderCharacterLockAsync(session2, () => _db.RedeemGachaTicketAsync(session2.GameInfoId, new StorageItem(session2.BoxRowId[cell], itemId, 0, cell, 0, 0, Posted: false, 0, 0L), ticket.Second, ticket.Amount));
				if (result.HasValue)
				{
					session2.ClearBoxCell(cell);
				}
				return result;
			}
		}
		return null;
	}

	private long? CellLevelExp(int npc, byte level)
	{
		if (!_cellLevelCurve.TryGetValue((npc, level), out var value))
		{
			return null;
		}
		return value;
	}

	public async Task<GamePointSettlementResult> ApplyCompetitiveGamePointAsync(ClientSession session, CompetitiveGamePoint gamePoint)
	{
		ClientSession session2 = session;
		if (!MatchesSession(session2, gamePoint))
		{
			return FailedGamePoint(session2);
		}
		if (gamePoint.CellExp.Count != 3)
		{
			return FailedGamePoint(session2);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session2.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		checked
		{
			try
			{
				CharacterProgressionState characterProgressionState = CurrentProgression(session2);
				CharacterProgressionState after = CharacterProgression.Project(characterProgressionState, gamePoint.Exp, (byte level) => LevelUpThreshold(session2.CharClass, level));
				uint nextGold = session2.Gold + gamePoint.Gold;
				uint nextResultPoints = gamePoint.Player.ResultPoints + gamePoint.Exp;
				IReadOnlyList<CellProgressionChange> cells = ProjectCells(session2, gamePoint.CellExp, uint.MaxValue);
				GamePointSettlementRequest request = new GamePointSettlementRequest(gamePoint.Identity, gamePoint.Award, characterProgressionState, after)
				{
					Cells = cells
				};
				GamePointSettlementResult result = await _db.SettleGamePointAsync(request);
				if (result.Status != GamePointSettlementStatus.Applied)
				{
					return result;
				}
				session2.CharExp = after.Exp;
				session2.CharLevel = after.Level;
				session2.CharLevelPoint = after.LevelPoint;
				session2.Gold = nextGold;
				session2.ApplyCellProgression(cells);
				lock (gamePoint.Field.SyncRoot)
				{
					gamePoint.Player.ResultPoints = nextResultPoints;
				}
				if (result.LevelUps > 0)
				{
					Log.Ok("level", "[{0}] char {1} LEVEL UP -> {2} (+{3}, exp total {4})", session2.Slot, session2.ActiveCharId, after.Level, result.LevelUps, after.Exp);
				}
				return result;
			}
			catch (Exception ex)
			{
				Log.Error("field", "[{0}] error al aplicar game point: {1}", session2.Slot, ex.Message);
				return FailedGamePoint(session2);
			}
			finally
			{
				gate.Release();
			}
		}
	}

	private static bool MatchesSession(ClientSession session, CompetitiveGamePoint gamePoint)
	{
		if (gamePoint.Identity.CharacterId == session.ActiveCharId && gamePoint.Identity.GameInfoId == session.GameInfoId && gamePoint.Identity.MatchId != Guid.Empty)
		{
			return gamePoint.Identity.Round > 0;
		}
		return false;
	}

	private static CharacterProgressionState CurrentProgression(ClientSession session)
	{
		return new CharacterProgressionState(session.CharExp, session.CharLevel, (ushort)Math.Min(session.CharLevelPoint, 65535u));
	}

	private IReadOnlyList<CellProgressionChange> ProjectCells(ClientSession session, IReadOnlyList<uint> reportedExp, uint maxAppliedExp = 100u)
	{
		IReadOnlyList<EquippedCellState> equippedCellStates = session.GetEquippedCellStates();
		CellProgressionChange[] array = new CellProgressionChange[3];
		for (int i = 0; i < array.Length; i++)
		{
			array[i] = CellProgression.Project(equippedCellStates[i], reportedExp[i], CellLevelExp, _cellLevel99Cap, maxAppliedExp);
		}
		return array;
	}

	private static GamePointSettlementResult FailedGamePoint(ClientSession session)
	{
		CharacterProgressionState progression = CurrentProgression(session);
		return new GamePointSettlementResult(GamePointSettlementStatus.Failed, progression.Level, progression);
	}

	public GmFieldEntrySnapshot QueryGmFieldEntry(ushort fieldId)
	{
		int num = Math.Clamp(_cfg.MaxField, 1, 65536);
		if (fieldId >= num)
		{
			return new GmFieldEntrySnapshot(GmFieldEntryStatus.OutOfRange, fieldId);
		}
		Field field;
		lock (Fields)
		{
			field = Fields.Find((Field candidate) => candidate.Id == fieldId);
		}
		if (field == null)
		{
			return new GmFieldEntrySnapshot(GmFieldEntryStatus.Free, fieldId);
		}
		lock (field.SyncRoot)
		{
			if (field.State == 0)
			{
				return new GmFieldEntrySnapshot(GmFieldEntryStatus.Free, fieldId);
			}
			return new GmFieldEntrySnapshot(GmFieldEntryStatus.Success, fieldId, field.Name, field.CreatorCharacterName);
		}
	}

	public async Task<GradeUpOutcome> ApplyGradeUpAsync(ClientSession session, GradeUpRequest request)
	{
		ClientSession session2 = session;
		byte tool = request.ToolCell;
		byte target = request.TargetCell;
		int rowId = ((target < session2.BoxRowId.Count) ? session2.BoxRowId[target] : 0);
		ItemGrade current = session2.RowGrade(rowId) ?? ItemGrade.Default;
		GradeUpOutcome rejected = new GradeUpOutcome(3, current, Array.Empty<byte>(), Consumed: false);
		if (session2.GameInfoId <= 0 || !DistinctCells(tool, target) || !BoxCellHolds(session2, tool, request.ToolId) || !BoxCellHolds(session2, target, request.TargetId) || !_itemDefs.TryGetValue(request.TargetId, out ItemDef value) || !value.Enchantable || RecordLevel925.IsCreature(request.TargetId))
		{
			return rejected;
		}
		int level = session2.BoxLevel[target];
		GradeUpDecision decision = GradeUpRules.Decide(request.ToolId, level, current, new GradeUpRolls(NextRoll(), NextRoll(), NextRoll(), NextRoll()));
		byte result = decision.Result;
		if ((result != 0 && result != 5) || 1 == 0)
		{
			return rejected with
			{
				Result = decision.Result
			};
		}
		if (!(await UnderCharacterLockAsync(session2, () => _db.ApplyGradeUpAsync(new GradeUpCommand(session2.GameInfoId, new StorageItem(session2.BoxRowId[tool], request.ToolId, 0, tool, 0, 0, Posted: false, 0, 0L), new StorageItem(rowId, request.TargetId, level, target, 0, 0, Posted: false, 0, 0L), current, decision)))))
		{
			return rejected with
			{
				Result = 3
			};
		}
		session2.ClearBoxCell(tool);
		if (decision.Upgraded)
		{
			session2.SetRowGrade(rowId, decision.Grade);
			session2.BoxLevel[target] = 0;
		}
		return new GradeUpOutcome(decision.Result, decision.Grade, decision.AddedOptions, Consumed: true);
	}

	private async Task InventoryExpirationLoopAsync(CancellationToken cancellationToken)
	{
		while (!cancellationToken.IsCancellationRequested)
		{
			try
			{
				await Task.Delay(TimeSpan.FromSeconds(15L), cancellationToken);
				await PurgeOnlineInventoryAsync();
			}
			catch (OperationCanceledException)
			{
				break;
			}
			catch (Exception ex2)
			{
				Log.Warn("inventory", "vencimiento online: {0}", ex2.Message);
			}
		}
	}

	private Dictionary<int, List<int>> AutoPermanentItems()
	{
		return _autoPermanentItems ?? (_autoPermanentItems = AutoPermanentRules.GroupByRequiredDays(from item in _itemDefs.Values
			where item.AutoPermanentDays > 0
			select (Id: item.Id, AutoPermanentDays: item.AutoPermanentDays)));
	}

	private async Task PurgeOnlineInventoryAsync()
	{
		Dictionary<int, List<ClientSession>> dictionary = new Dictionary<int, List<ClientSession>>();
		foreach (ClientSession session in Sessions)
		{
			if (session.Connected && session.GameInfoId > 0 && session.ActiveCharId > 0)
			{
				if (!dictionary.TryGetValue(session.GameInfoId, out var value))
				{
					value = (dictionary[session.GameInfoId] = new List<ClientSession>());
				}
				value.Add(session);
			}
		}
		foreach (var (userId, sessions) in dictionary)
		{
			await PurgeOnlineAccountAsync(userId, sessions);
		}
	}

	private async Task PurgeOnlineAccountAsync(int userId, List<ClientSession> sessions)
	{
		SemaphoreSlim gate = _characterLocks.GetOrAdd(userId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			int converted = await _db.ApplyAutoPermanentAsync(userId, AutoPermanentItems());
			if (await _db.PurgeExpiredInventoryAsync(userId) <= 0 && converted <= 0)
			{
				return;
			}
			IReadOnlyList<StorageItem> storage = await _db.LoadStorageItemsAsync(userId);
			foreach (ClientSession session in sessions)
			{
				await session.ApplyOnlineInventoryRefreshAsync(await _db.LoadItemsAsync(session.ActiveCharId), storage, await _db.LoadQuickslotAsync(userId, session.ActiveCharId));
				ClientSession clientSession = session;
				clientSession.LoginCharList = await BuildLoginCharListAsync(session);
			}
			Log.Info("inventory", "vencimiento online actualizó {0} sesión(ões) del user {1}", sessions.Count, userId);
		}
		finally
		{
			gate.Release();
		}
	}

	private async Task<InventoryHydration> HydrateInventoryAsync(ClientSession session, CharacterInfo character, string flow)
	{
		CharacterInfo character2 = character;
		List<UserItem> activeItems = await NormalizeLegacyActiveSlotsAsync(items: await _db.LoadItemsAsync(character2.Id), userId: session.GameInfoId, characterId: character2.Id, flow: flow);
		List<UserItem> invalidItems = activeItems.FindAll((UserItem item) => !IsActiveItemValid(character2, item));
		if (invalidItems.Count > 0)
		{
			int num = await _db.MoveInvalidItemsToStorageAsync(session.GameInfoId, character2.Id, invalidItems.ConvertAll((UserItem item) => item.Id), StorageCapacity(session));
			if (num < 0)
			{
				Log.Error(flow, "[{0}] equipamiento incompatible no pudo ser normalizado", session.Slot);
			}
			else
			{
				Log.Warn(flow, "[{0}] {1} objeto(ns) incompatible(is) movido(s) al storage ({2})", session.Slot, num, DescribeItems(invalidItems));
				activeItems = await _db.LoadItemsAsync(character2.Id);
			}
		}
		List<StorageItem> storageItems = await LoadNormalizedStorageAsync(session, flow);
		session.Items = activeItems;
		ClientSession clientSession = session;
		clientSession.LoadRowSockets(await _db.LoadItemSocketsAsync(session.GameInfoId));
		clientSession = session;
		clientSession.LoadRowGrades(await _db.LoadItemGradesAsync(session.GameInfoId));
		session.SetBoxItems(storageItems);
		session.LoadActiveItems(activeItems);
		clientSession = session;
		clientSession.LoadPotionSlot(await _db.LoadQuickslotAsync(session.GameInfoId, character2.Id));
		if (!(await session.PersistStorageLayoutAsync(character2.Id)))
		{
			Log.Warn(flow, "[{0}] layout del almacén no pudo ser normalizado", session.Slot);
		}
		int count = storageItems.FindAll((StorageItem item) => IsBoxDisplayable(item.ItemId)).Count;
		return new InventoryHydration(activeItems.Count, count, storageItems.Count - count);
	}

	private static string DescribeItems(List<UserItem> items)
	{
		return string.Join(", ", items.ConvertAll((UserItem item) => $"fila {item.Id} item {item.ItemId} slot {item.Slot}"));
	}

	private async Task<List<UserItem>> NormalizeLegacyActiveSlotsAsync(int userId, int characterId, List<UserItem> items, string flow)
	{
		HashSet<byte> hashSet = new HashSet<byte>();
		foreach (UserItem item in items)
		{
			if (item.Slot < 23)
			{
				hashSet.Add(item.Slot);
			}
		}
		List<UserItem> list = new List<UserItem>(items);
		List<(UserItem, byte)> list2 = new List<(UserItem, byte)>();
		bool flag = true;
		while (flag)
		{
			flag = false;
			UserItem[] array = list.ToArray();
			foreach (UserItem userItem in array)
			{
				if (userItem.Slot >= 23)
				{
					list.Remove(userItem);
					continue;
				}
				ItemDef itemDef = FindItemDef(userItem.ItemId);
				if (itemDef == null || EquipmentRules.CanOccupySlot(itemDef, userItem.Slot) || !EquipmentRules.TryCanonicalActiveSlot(itemDef, out var slot))
				{
					list.Remove(userItem);
				}
				else if (hashSet.Add(slot))
				{
					hashSet.Remove(userItem.Slot);
					list2.Add((userItem, slot));
					list.Remove(userItem);
					flag = true;
				}
			}
		}
		if (list2.Count == 0)
		{
			return items;
		}
		int moved = 0;
		foreach (var (userItem2, slot2) in list2)
		{
			if (await _db.RelocateActiveItemAsync(userId, characterId, userItem2.Id, slot2))
			{
				moved++;
			}
		}
		if (moved > 0)
		{
			Log.Warn(flow, "[char {0}] {1} fila(s) de equipo reubicada(s) al slot canónico v925", characterId, moved);
		}
		return await _db.LoadItemsAsync(characterId);
	}

	private async Task<List<StorageItem>> LoadNormalizedStorageAsync(ClientSession session, string flow)
	{
		List<StorageItem> list = await _db.LoadStorageItemsAsync(session.GameInfoId);
		List<StorageItem> sets = list.FindAll((StorageItem item) => IsSet(item.ItemId));
		if (sets.Count == 0)
		{
			return list;
		}
		foreach (StorageItem item in sets)
		{
			await _db.UnpackSetInStorageAsync(session.GameInfoId, item, ExpandSetMembers(item.ItemId), StorageCapacity(session));
		}
		Log.Ok(flow, "[{0}] {1} set(s) legado(s) type-10 processado(s) no armazém", session.Slot, sets.Count);
		return await _db.LoadStorageItemsAsync(session.GameInfoId);
	}

	public async Task<int?> UseItemChangeAsync(ClientSession session, ItemChangeRequest request)
	{
		byte consumable = request.ConsumableSlot;
		byte target = request.TargetSlot;
		if (session.GameInfoId <= 0 || consumable == target || !BoxCellHolds(session, consumable, 10083) || target >= session.BoxItems.Count || session.BoxItems[target] == 0 || session.BoxRowId[target] <= 0)
		{
			return null;
		}
		int oldItemId = session.BoxItems[target];
		ItemDef itemDef = FindItemDef(oldItemId);
		byte? b = ((itemDef == null) ? null : ItemChangeRules.ClassOf(itemDef.Class));
		if (itemDef == null || !b.HasValue || b != request.OldClass)
		{
			return null;
		}
		int? newItemId = ItemChangeRules.Candidate(oldItemId, b.Value, itemDef.Type, request.NewClass);
		ItemDef itemDef2 = ((!newItemId.HasValue) ? null : FindItemDef(newItemId.Value));
		if (itemDef2 == null || ItemChangeRules.ClassOf(itemDef2.Class) != request.NewClass)
		{
			return null;
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			if (!(await _db.ChangeItemClassAsync(new ItemChangeCommand(session.GameInfoId, new StorageItem(session.BoxRowId[consumable], 10083, 0, consumable, 0, 0, Posted: false, 0, 0L), new StorageItem(session.BoxRowId[target], oldItemId, 0, target, 0, 0, Posted: false, 0, 0L), newItemId.Value))).GetValueOrDefault())
			{
				return null;
			}
			session.BoxItems[target] = newItemId.Value;
			session.SetRowAppearance(session.BoxRowId[target], 0);
			session.ClearBoxCell(consumable);
			return newItemId;
		}
		finally
		{
			gate.Release();
		}
	}

	private static DateOnly KillRankingDay()
	{
		return DateOnly.FromDateTime(DateTime.Now);
	}

	internal void CreditKillRanking(Field field, int victimSeat, int killerSeat)
	{
		PlayerRec playerRec = field.RecAt(killerSeat);
		if (playerRec == null || playerRec.IsBot)
		{
			return;
		}
		ClientSession session = playerRec.Session;
		if (session == null)
		{
			return;
		}
		playerRec = field.RecAt(victimSeat);
		bool victimHuman = playerRec != null && !playerRec.IsBot && playerRec.Session != null;
		bool flag = KillRankingRules.IsCredited(field.Mode, victimSeat, killerSeat, victimHuman, killerHuman: true);
		SyncKillRankingAsync(session, flag);
		if (flag)
		{
			ClientSession clientSession = field.RecAt(victimSeat)?.Session;
			if (clientSession != null)
			{
				RecordKillAchievements(session, clientSession, field.IsClanWar && clientSession.ClanId != session.ClanId);
			}
		}
	}

	internal Task RefreshKillRankingAsync(ClientSession session)
	{
		return SyncKillRankingAsync(session, credit: false);
	}

	internal async Task SendPlayerInfo925Async(ClientSession viewer, ClientSession target)
	{
		try
		{
			int characterId = target.ActiveCharId;
			bool flag = characterId > 0;
			IReadOnlyDictionary<int, KillRanking> readOnlyDictionary = default(IReadOnlyDictionary<int, KillRanking>);
			if (flag)
			{
				readOnlyDictionary = await _db.LoadKillRankingsAsync((IReadOnlyCollection<int>)(object)new int[1] { characterId }, KillRankingDay());
				flag = readOnlyDictionary != null;
			}
			KillRanking kills = (flag ? readOnlyDictionary.GetValueOrDefault(characterId) : default(KillRanking));
			viewer.SendEncryptedFrame(target.BuildPlayerInfo925(kills));
		}
		catch (Exception ex)
		{
			Log.Error("lobby", "[{0}] ver info de '{1}': {2}", viewer.Slot, target.CharName, ex.Message);
		}
	}

	private async Task SyncKillRankingAsync(ClientSession session, bool credit)
	{
		ClientSession session2 = session;
		int characterId = session2.ActiveCharId;
		if (characterId <= 0)
		{
			return;
		}
		try
		{
			await UnderCharacterLockAsync(session2, async delegate
			{
				DateOnly today = KillRankingDay();
				KillRanking? killRanking = ((!credit) ? (await _db.LoadKillRankingsAsync((IReadOnlyCollection<int>)(object)new int[1] { characterId }, today))?.GetValueOrDefault(characterId) : (await _db.RecordHumanKillAsync(characterId, today)));
				KillRanking? killRanking2 = killRanking;
				if (killRanking2.HasValue)
				{
					KillRanking value = killRanking2.GetValueOrDefault();
					if (session2.ActiveCharId == characterId)
					{
						session2.SendEncryptedFrame(KillRankingFrames925.Build(characterId, value));
						CharList loginCharList = session2.LoginCharList;
						if ((object)loginCharList != null)
						{
							session2.LoginCharList = loginCharList with
							{
								Chars = loginCharList.Chars.Select((CharSummary c) => (c.CharacterId != characterId) ? c : c with
								{
									Kills = value
								}).ToList()
							};
						}
						Log.Info("kills", "[{0}] char={1}{2}: {3} kills (puesto {4}), hoy {5}, récord diario {6} (puesto {7})", session2.Slot, characterId, credit ? " +1" : "", value.TotalKills, value.TotalRank, value.TodayKills, value.DailyMax, value.DailyRank);
						return true;
					}
				}
				return false;
			});
		}
		catch (Exception ex)
		{
			Log.Error("kills", "[{0}] Kill Ranking char={1}: {2}", session2.Slot, characterId, ex.Message);
		}
	}

	private void StartLadderListener()
	{
		if (!LadderEnabled)
		{
			return;
		}
		if (_cfg.Ladder.Port == _cfg.Port)
		{
			Log.Warn("ladder", "[Ladder] Port no puede ser el puerto del World ({0}); Ladder desactivado", _cfg.Port);
			return;
		}
		try
		{
			Socket listener = new Socket(AddressFamily.InterNetwork, SocketType.Stream, ProtocolType.Tcp);
			listener.SetSocketOption(SocketOptionLevel.Socket, SocketOptionName.ReuseAddress, optionValue: true);
			listener.Bind(new IPEndPoint(_cfg.ListenAddress, _cfg.Ladder.Port));
			listener.Listen(128);
			_ladderListener = listener;
			Task.Run(() => AcceptLoopAsync(listener, ladder: true, _cts.Token));
			Log.Ok("ladder", "Conexión TCP del Ladder disponible en el puerto {0}", _cfg.Ladder.Port);
		}
		catch (SocketException ex)
		{
			Log.Error("ladder", "no se pudo abrir el puerto Ladder {0}: {1}", _cfg.Ladder.Port, ex.Message);
		}
	}

	public byte LadderSearch(ClientSession session, byte mode, byte total, ReadOnlySpan<byte> selectedMaps = default(ReadOnlySpan<byte>))
	{
		if (!LadderEnabled || !session.IsLadder)
		{
			return 1;
		}
		if (!LadderRules.IsValidTotal(total))
		{
			return 2;
		}
		if (!LadderRules.CanSearch(session.ActiveCharId, session.FieldId, session.Status))
		{
			return 4;
		}
		byte[] array = LadderRules.SelectedMaps(selectedMaps, (IReadOnlyCollection<byte>)(object)_cfg.Ladder.Maps);
		if (array.Length == 0)
		{
			return 2;
		}
		if (!_ladderQueue.Enqueue(session, total / 2, session.Ladder.Points, (IReadOnlyCollection<byte>?)(object)array))
		{
			return 3;
		}
		session.LadderSearchMode = mode;
		Log.Info("ladder", "[{0}] '{1}' busca Ladder {2} vs {2} en {5} (puntos {3}, en cola {4})", session.Slot, session.CharName, total / 2, session.Ladder.Points, _ladderQueue.Count, string.Join(",", array));
		return 0;
	}

	public bool LadderCancel(ClientSession session)
	{
		return _ladderQueue.Remove(session);
	}

	internal void LeaveLadderQueue(ClientSession session)
	{
		_ladderQueue.Remove(session);
	}

	public void TryStartLadderMatch(int teamSize)
	{
		LadderTeams<ClientSession> teams = _ladderQueue.TryMatch(teamSize, (ClientSession session) => session.Connected && session.IsLadder && session.ActiveCharId > 0 && session.FieldId < 0);
		if (teams == null)
		{
			return;
		}
		ClientSession clientSession = teams.TeamA[0];
		byte mode = clientSession.LadderSearchMode;
		RoomCreationOptions roomCreationOptions = LadderRoomOptions(teamSize, teams.Map);
		Field field;
		try
		{
			field = CreateField(roomCreationOptions, clientSession, delegate(Field created)
			{
				created.ConfigureLadder(teams, mode);
			});
		}
		catch (InvalidOperationException ex)
		{
			Log.Warn("ladder", "no se pudo crear la sala Ladder: {0}", ex.Message);
			foreach (ClientSession item in teams.All)
			{
				item.SendEncryptedFrame(LadderFrames.SearchAck(mode, (byte)(teamSize * 2), 4));
			}
			return;
		}
		field.CreateRecord925 = RoomCreationCompatibility.BuildRecordV925(roomCreationOptions, 2);
		field.CreateRecord925[253] = RoomCreationCompatibility.LadderRecordMode(roomCreationOptions.MapId, field.CreateRecord925[253]);
		List<ClientSession> list = new List<ClientSession> { clientSession };
		foreach (ClientSession item2 in teams.All)
		{
			if (item2 != clientSession)
			{
				if (JoinField(item2, field, asMaster: false))
				{
					list.Add(item2);
				}
				else
				{
					item2.SendEncryptedFrame(LadderFrames.CancelAck(mode, 0));
				}
			}
		}
		foreach (ClientSession item3 in list)
		{
			item3.EnterLadderRoom(field);
		}
		Log.Ok("ladder", "sala Ladder {0}: {1} vs {2} en el mapa {3} ({4})", field.Id, string.Join(",", teams.TeamA.Select((ClientSession player) => player.CharName)), string.Join(",", teams.TeamB.Select((ClientSession player) => player.CharName)), field.MapId, string.Join(",", list.Select((ClientSession player) => player.CharName)));
	}

	private RoomCreationOptions LadderRoomOptions(int teamSize, byte? agreedMap)
	{
		byte[] maps = _cfg.Ladder.Maps;
		byte mapId = (byte)(((int?)agreedMap) ?? ((maps.Length == 0) ? 171 : maps[Random.Shared.Next(maps.Length)]));
		return new RoomCreationOptions
		{
			Name = "Ladder",
			MapId = mapId,
			Mode = _cfg.Ladder.Mode,
			Rounds = _cfg.Ladder.Rounds,
			FragLimit = _cfg.Ladder.Kills,
			LevelRangeCode = 1,
			DurationSeconds = _cfg.Ladder.DurationSeconds,
			CapacityOverride = (byte)(teamSize * 2),
			Searchable = false
		};
	}

	private void NoteLadderDeparture(Field field, ClientSession session)
	{
		if (field.IsLadder && field.State == 2 && !(field.MatchId == Guid.Empty) && session.ActiveCharId > 0)
		{
			SettleLadderDeserterAsync(field.MatchId, session, session.ActiveCharId);
		}
	}

	private async Task SettleLadderDeserterAsync(Guid matchId, ClientSession session, int characterId)
	{
		IReadOnlyDictionary<int, LadderRecord> readOnlyDictionary = await _db.SettleLadderAsync(matchId, new(int, LadderOutcome)[1] { (characterId, LadderOutcome.Disconnect) });
		if (readOnlyDictionary != null && readOnlyDictionary.TryGetValue(characterId, out var value))
		{
			session.SetLadder(characterId, value);
			if (session.Connected)
			{
				session.SendEncryptedFrame(LadderFrames.Character(characterId, value));
			}
			Log.Info("ladder", "[{0}] '{1}' abandonó la partida Ladder: {2} puntos", session.Slot, session.CharName, value.Points);
		}
	}

	internal void LadderRoundEnded(Field field)
	{
		LadderCapture ladderCapture;
		Guid matchId;
		lock (field.SyncRoot)
		{
			if (!field.IsLadder || field.LadderResultsSent || field.MatchId == Guid.Empty)
			{
				return;
			}
			byte winner = (byte)((field.Wins0 <= field.Wins1) ? ((field.Wins1 > field.Wins0) ? 1 : 2) : 0);
			ladderCapture = CaptureLadder(field, winner);
			if (ladderCapture == null)
			{
				return;
			}
			field.LadderResultsSent = true;
			matchId = field.MatchId;
		}
		SettleLadderMatchAsync(matchId, ladderCapture);
	}

	internal void ReturnLadderPlayersToLobby(Field field)
	{
		ClientSession[] array;
		lock (field.SyncRoot)
		{
			array = (from slot in field.Slots
				where slot.Occupied && slot.Session != null
				select slot.Session).ToArray();
			if (!field.Settled)
			{
				SettleMatchAsync(field);
			}
		}
		ClientSession[] array2 = array;
		foreach (ClientSession clientSession in array2)
		{
			if (clientSession.Connected)
			{
				clientSession.SendMessage(70, FieldLifecycleFrames.Exit(clientSession.FieldSeat));
				clientSession.BeginFieldExit();
			}
		}
	}

	private static LadderCapture? CaptureLadder(Field field, byte winner)
	{
		if (!field.IsLadder || field.Mode == 0)
		{
			return null;
		}
		List<LadderPlayer> list = new List<LadderPlayer>();
		PlayerRec[] slots = field.Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Occupied)
			{
				ClientSession session = playerRec.Session;
				if (session != null && session.ActiveCharId > 0)
				{
					list.Add(new LadderPlayer(session, session.ActiveCharId, (byte)playerRec.Slot, LadderRules.OutcomeFor(playerRec.Team, winner)));
				}
			}
		}
		if (list.Count != 0)
		{
			return new LadderCapture(winner, list);
		}
		return null;
	}

	private async Task<bool> SettleLadderMatchAsync(Guid matchId, LadderCapture capture)
	{
		IReadOnlyDictionary<int, LadderRecord> readOnlyDictionary = await _db.SettleLadderAsync(matchId, capture.Players.Select((LadderPlayer player) => (CharacterId: player.CharacterId, Outcome: player.Outcome)).ToArray());
		if (readOnlyDictionary == null)
		{
			return false;
		}
		List<(byte, LadderRecord)> list = new List<(byte, LadderRecord)>();
		foreach (LadderPlayer player in capture.Players)
		{
			if (readOnlyDictionary.TryGetValue(player.CharacterId, out var value))
			{
				player.Session.SetLadder(player.CharacterId, value);
				list.Add((player.Seat, value));
				Log.Ok("ladder", "char {0} seat {1}: {2} -> {3} puntos (nivel {4}, puesto {5})", player.CharacterId, player.Seat, player.Outcome, value.Points, value.Level, value.Ranking);
			}
		}
		if (list.Count == 0)
		{
			return true;
		}
		byte[] plaintext = LadderFrames.Results(capture.Winner, list);
		foreach (LadderPlayer player2 in capture.Players)
		{
			if (player2.Session.Connected && readOnlyDictionary.TryGetValue(player2.CharacterId, out var value2))
			{
				player2.Session.SendEncryptedFrame(plaintext);
				player2.Session.SendEncryptedFrame(LadderFrames.Character(player2.CharacterId, value2));
			}
		}
		return true;
	}

	public Task<IReadOnlyDictionary<int, LadderRecord>> LoadLadderAsync(IEnumerable<int> characterIds)
	{
		return _db.LoadLadderAsync(characterIds);
	}

	internal void DropEventLetter(Field field, int victimSeat)
	{
		LetterEventConfig letterEvent = LetterEvent;
		if (!(letterEvent == null) && LetterEventRules.Drops(letterEvent, field.Mode, RCashBagRules.SecureUnit))
		{
			byte? b = LetterEventRules.Roll(letterEvent, field.Mode, RCashBagRules.SecureUnit);
			if (b.HasValue && field.RecAt(victimSeat) != null)
			{
				LetterDrop drop = field.AddLetterDrop(b.Value);
				field.BroadcastFieldPlaying(124, LetterEventFrames925.DropPayload(drop, (byte)victimSeat));
				Log.Info("event", "field={0} caja de letra {1} (letra {2}) en el asiento {3}", field.Id, drop.Id, drop.Letter, victimSeat);
			}
		}
	}

	public async Task<(byte Letter, LetterState State)?> ClaimEventLetterAsync(ClientSession session, uint dropId)
	{
		ClientSession session2 = session;
		LetterEventConfig config = LetterEvent;
		Field field = GetField(session2.FieldId);
		if (config == null || field == null || session2.GameInfoId <= 0)
		{
			return null;
		}
		LetterDrop? letterDrop = field.ClaimLetterDrop(dropId, Environment.TickCount64);
		if (letterDrop.HasValue)
		{
			LetterDrop drop = letterDrop.GetValueOrDefault();
			bool powerUser = session2.PowerUserActiveAt(DateTime.Now);
			LetterState? letterState = await UnderCharacterLockAsync(session2, () => _db.CollectLetterAsync(session2.GameInfoId, (LetterState current) => LetterEventRules.Collect(config, current, drop.Letter, powerUser)));
			if (!letterState.HasValue)
			{
				return null;
			}
			Log.Ok("event", "[{0}] recogió la caja {1}: letra {2}, puntos {3}, letras 0x{4:X}{5}", session2.Slot, drop.Id, drop.Letter, letterState.Value.Points, letterState.Value.Letters, powerUser ? " (Power User)" : "");
			return (drop.Letter, letterState.Value);
		}
		return null;
	}

	private void StartLimitedSale(CancellationToken cancellationToken)
	{
		_limitedSaleFile = new LimitedSaleScheduleFile(Path.Combine(ConfigDirectory(), "venta-limitada.json"));
		_limitedSaleFile.Reload();
		_limitedSaleOpen = LimitedSale?.IsOpen(DateTime.Now) ?? false;
		Task.Run(() => LimitedSaleLoopAsync(cancellationToken));
	}

	private string ConfigDirectory()
	{
		return Path.GetDirectoryName(Path.GetFullPath(string.IsNullOrWhiteSpace(_cfg.SourcePath) ? "worldserver.ini" : _cfg.SourcePath)) ?? ".";
	}

	private async Task LimitedSaleLoopAsync(CancellationToken cancellationToken)
	{
		while (!cancellationToken.IsCancellationRequested)
		{
			try
			{
				await Task.Delay(TimeSpan.FromSeconds(15L), cancellationToken);
				bool num = _limitedSaleFile.Reload();
				bool flag = LimitedSale?.IsOpen(DateTime.Now) ?? false;
				if (!num && flag == _limitedSaleOpen)
				{
					continue;
				}
				_limitedSaleOpen = flag;
				Log.Ok("shop", "venta limitada {0}: se actualiza a los jugadores conectados", flag ? "abierta" : "cerrada");
				foreach (ClientSession session in Sessions)
				{
					if (session.Authenticated && session.SlotActive)
					{
						await session.SendLimitedSaleStateAsync();
					}
				}
			}
			catch (OperationCanceledException)
			{
				break;
			}
			catch (Exception ex2)
			{
				Log.Warn("shop", "venta limitada: {0}", ex2.Message);
			}
		}
	}

	public void BroadcastLimitedSaleRecount(int itemId, int remaining)
	{
		byte[] plaintext = LimitedSaleFrames.Recount(checked((ushort)itemId), (ushort)Math.Clamp(remaining, 0, 65535));
		foreach (ClientSession session in Sessions)
		{
			if (session.Authenticated && session.SlotActive)
			{
				session.SendEncryptedFrame(plaintext);
			}
		}
	}

	internal async Task SendPlayerDetail925Async(ClientSession session, string name)
	{
		byte[] frame = LobbyInfoFrames925.DetailFailed();
		try
		{
			(CharacterInfo, uint)? tuple = await _db.LoadCharacterByNameAsync(name);
			if (tuple.HasValue)
			{
				(CharacterInfo, uint) valueOrDefault = tuple.GetValueOrDefault();
				CharacterInfo character = valueOrDefault.Item1;
				uint created = valueOrDefault.Item2;
				byte[] ranks = await _db.LoadStageRanksAsync(character.Id);
				ZombieRecord925 zombie = await _db.LoadZombieRecordAsync(character.Id);
				frame = LobbyInfoFrames925.Detail(new PlayerDetail925(character.Name, character.Class, character.Level, character.Advance, character.Exp, created, ranks, character.TotalRank, character.ClassRank, character.Win, character.Lose, character.Draw, zombie));
				Log.Info("lobby-info", "[{0}] Detailed Info de {1}: clase {2} nivel {3}, {4}/{5}/{6}", session.Slot, character.Name, character.Class, character.Level, character.Win, character.Lose, character.Draw);
			}
			else
			{
				Log.Warn("lobby-info", "[{0}] Detailed Info: no existe el personaje {1}", session.Slot, name);
			}
		}
		catch (Exception ex)
		{
			Log.Error("lobby-info", "[{0}] Detailed Info {1}: {2}", session.Slot, name, ex.Message);
			frame = LobbyInfoFrames925.DetailFailed();
		}
		session.SendEncryptedFrame(frame);
	}

	internal void SendMasterApprentice925(ClientSession session)
	{
		session.SendEncryptedFrame(LobbyInfoFrames925.MasterApprenticeEmpty());
		Log.Info("lobby-info", "[{0}] Master Apprentice Info: sin relaciones", session.Slot);
	}

	private async Task LoginRewardLoopAsync(CancellationToken cancellationToken)
	{
		while (!cancellationToken.IsCancellationRequested)
		{
			try
			{
				await Task.Delay(TimeSpan.FromMinutes(1L), cancellationToken);
				foreach (ClientSession session in Sessions)
				{
					if (session.Connected && session.GameInfoId > 0 && session.ActiveCharId > 0 && session.LoginRewardShown)
					{
						LoginGauge? loginGauge = await _db.AdvanceLoginGaugeAsync(session.GameInfoId, tick: true);
						if (loginGauge.HasValue)
						{
							LoginGauge valueOrDefault = loginGauge.GetValueOrDefault();
							session.SendLoginRewardState(valueOrDefault);
						}
					}
				}
			}
			catch (OperationCanceledException)
			{
				break;
			}
			catch (Exception ex2)
			{
				Log.Warn("login", "barra de conexión: {0}", ex2.Message);
			}
		}
	}

	public Task<LoginRewardClaim?> ClaimLoginRewardAsync(ClientSession session)
	{
		ClientSession session2 = session;
		return UnderCharacterLockAsync(session2, () => _db.ClaimLoginRewardAsync(session2.GameInfoId, RandomNumberGenerator.GetInt32(100)));
	}

	public async Task<LotteryPurchaseResult> PurchaseLotteryTicketAsync(ClientSession session, byte paymentType, LotteryNumbers numbers)
	{
		if (session.GameInfoId <= 0 || string.IsNullOrEmpty(session.UserId))
		{
			return new LotteryPurchaseResult(LotteryPurchaseStatus.Rejected, 0, 0, 0);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			return await _db.PurchaseLotteryTicketAsync(new LotteryPurchaseCommand(session.GameInfoId, session.UserId, paymentType, numbers));
		}
		finally
		{
			gate.Release();
		}
	}

	public Task<LotteryPageResult> LoadLotteryTicketsAsync(ClientSession session, byte page)
	{
		return _db.LoadLotteryTicketsAsync(session.GameInfoId, page);
	}

	public async Task<bool> ChangeLuckyKeysAsync(ClientSession session, int delta)
	{
		uint? num = await _db.ChangeLuckyKeysAsync(session.GameInfoId, delta);
		if (!num.HasValue)
		{
			return false;
		}
		session.LuckyKeys = num.Value;
		return true;
	}

	public Task<bool> AwardStageLuckyKeyAsync(ClientSession session, byte stageRank)
	{
		if (!LuckyKeyRules.EarnsKey(stageRank))
		{
			return Task.FromResult(result: false);
		}
		return ChangeLuckyKeysAsync(session, 1);
	}

	private async Task MailNoticeLoopAsync(CancellationToken cancellationToken)
	{
		while (!cancellationToken.IsCancellationRequested)
		{
			try
			{
				await Task.Delay(TimeSpan.FromSeconds(30L), cancellationToken);
				List<ClientSession> online = Sessions.Where((ClientSession s) => s.Connected && s.GameInfoId > 0 && s.ActiveCharId > 0).ToList();
				if (online.Count == 0)
				{
					continue;
				}
				IReadOnlyDictionary<int, int> readOnlyDictionary = await _db.CountPendingPresentsAsync(online.Select((ClientSession s) => s.GameInfoId).Distinct().ToArray());
				if (readOnlyDictionary == null)
				{
					continue;
				}
				foreach (ClientSession item in online)
				{
					item.OnMailCount(readOnlyDictionary.GetValueOrDefault(item.GameInfoId));
				}
			}
			catch (OperationCanceledException)
			{
				break;
			}
			catch (Exception ex2)
			{
				Log.Warn("present", "aviso de correo: {0}", ex2.Message);
			}
		}
	}

	public async Task<MegaphoneFrames.Status> UseMegaphoneAsync(ClientSession session, MegaphoneRequest request, MegaphoneScope scope)
	{
		byte cell = request.Slot;
		if (session.GameInfoId <= 0 || cell >= session.BoxItems.Count || session.BoxItems[cell] != request.ItemId || session.BoxRowId[cell] <= 0)
		{
			return MegaphoneFrames.Status.SyncFailed;
		}
		if (scope == MegaphoneScope.Channel && session.ChannelId < 0)
		{
			return MegaphoneFrames.Status.SyncFailed;
		}
		if (!ModerateChat(session, null, ChatScope.Channel, request.Text, out string text))
		{
			return MegaphoneFrames.Status.SyncFailed;
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			bool? flag = await _db.ConsumeStorageUnitAsync(session.GameInfoId, session.BoxRowId[cell], request.ItemId);
			if (!flag.HasValue)
			{
				return MegaphoneFrames.Status.DbError;
			}
			if (flag == false)
			{
				return MegaphoneFrames.Status.SyncFailed;
			}
			session.ClearBoxCell(cell);
		}
		finally
		{
			gate.Release();
		}
		byte[] plaintext = MegaphoneFrames.Broadcast(session.CharName, text);
		int num = 0;
		foreach (ClientSession session2 in Sessions)
		{
			if (session2.Authenticated && session2.SlotActive && (scope != 0 || session2.ChannelId == session.ChannelId))
			{
				session2.SendEncryptedFrame(plaintext);
				num++;
			}
		}
		Log.Info("chat", "[{0}] megáfono {1} ({2}) de '{3}': {4} destinatario(s)", session.Slot, request.ItemId, scope, session.CharName, num);
		return MegaphoneFrames.Status.Sent;
	}

	public async Task<byte> UseAdventurerPackageAsync(ClientSession session, CharacterCellRequest request)
	{
		int itemId = CellItem(session, request.Cell);
		if (!BoxContentRules.IsAdventurerPackage(itemId) || request.CharacterId != (uint)session.ActiveCharId)
		{
			return 1;
		}
		if (session.CharLevel > 5)
		{
			return 3;
		}
		return (!(await PostBoxAsync(session, request.Cell, itemId))) ? ((byte)1) : ((byte)0);
	}

	public async Task<(byte Result, uint UsedAt)> UseRandomCubeAsync(ClientSession session, ItemCellRequest request)
	{
		ClientSession session2 = session;
		if (request.ItemId != 10098 || !BoxCellHolds(session2, request.Cell, request.ItemId))
		{
			return (Result: 1, UsedAt: 0u);
		}
		List<int> prizes = BoxPrizeResolver.Resolve(BoxContentRules.RandomCubeSpec, _itemDefs, session2.CharClass, RCashBagRules.SecureUnit);
		if (prizes == null)
		{
			return (Result: 1, UsedAt: 0u);
		}
		if (!(await UnderCharacterLockAsync(session2, () => _db.PostPackageAsync(session2.GameInfoId, StorageCell(session2, request.Cell, request.ItemId), prizes))))
		{
			return (Result: 1, UsedAt: 0u);
		}
		Log.Ok("shop", "[{0}] Random Cube casilla {1}: [{2}] al correo", session2.Slot, request.Cell, string.Join(",", prizes));
		return (Result: 0, UsedAt: checked((uint)StageLevelFreePolicy.CurrentMinuteMarker(DateTime.Now)));
	}

	private string PanelAnnouncementQueue()
	{
		return Path.Combine(ConfigDirectory(), "cola-anuncios");
	}

	private async Task PanelAnnouncementLoopAsync(CancellationToken cancellationToken)
	{
		string folder = PanelAnnouncementQueue();
		while (!cancellationToken.IsCancellationRequested)
		{
			try
			{
				await Task.Delay(TimeSpan.FromSeconds(2L), cancellationToken);
				if (!Directory.Exists(folder))
				{
					continue;
				}
				foreach (string item in Directory.GetFiles(folder, "*.txt").OrderBy<string, string>((string f) => f, StringComparer.Ordinal))
				{
					string text;
					try
					{
						text = File.ReadAllText(item, Encoding.UTF8).Trim();
						File.Delete(item);
					}
					catch (IOException)
					{
						continue;
					}
					if (text.Length != 0)
					{
						if (text.Length > 127)
						{
							text = text.Substring(0, 127);
						}
						BroadcastAnnouncement(text);
					}
				}
			}
			catch (OperationCanceledException)
			{
				break;
			}
			catch (Exception ex3)
			{
				Log.Warn("anuncio", "cola de anuncios del panel: {0}", ex3.Message);
			}
		}
	}

	private void BroadcastAnnouncement(string msg)
	{
		byte[] payload;
		using (PacketWriter packetWriter = new PacketWriter())
		{
			packetWriter.WriteWord(99).WriteCString(msg);
			payload = packetWriter.ToArray();
		}
		AdminNoticeAudience adminNoticeAudience = new AdminNoticeAudience(0, "");
		int num = 0;
		foreach (ClientSession session in Sessions)
		{
			AdminNoticeRecipient recipient = new AdminNoticeRecipient(session.Status, session.CharName, session.InField, session.FieldSecondary);
			if (session.Authenticated && adminNoticeAudience.Includes(recipient))
			{
				session.SendLobby(payload);
				num++;
			}
		}
		Log.Info("anuncio", "anuncio del panel enviado a {0} jugadores: {1}", num, msg);
	}

	public async Task<ParsHammerDecision> UseParsHammerAsync(ClientSession session, ParsHammerRequest request)
	{
		byte target = request.TargetSlot;
		byte hammer = request.HammerSlot;
		if (session.GameInfoId <= 0 || target == hammer || !BoxCellHolds(session, target, request.TargetItemId) || !BoxCellHolds(session, hammer, request.HammerItemId) || !ParsHammerRules.IsHammer(request.HammerItemId))
		{
			return new ParsHammerDecision(ParsHammerStatus.Unusable);
		}
		ItemDef targetDef = FindItemDef(request.TargetItemId);
		ItemDef hammerDef = FindItemDef(request.HammerItemId);
		if (targetDef == null || hammerDef == null)
		{
			return new ParsHammerDecision(ParsHammerStatus.Unusable);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			ParsHammerDecision result = await _db.RenewWithParsHammerAsync(new ParsHammerCommand(session.GameInfoId, new StorageItem(session.BoxRowId[target], request.TargetItemId, 0, target, 0, 0, Posted: false, 0, 0L), targetDef.Renewable, new StorageItem(session.BoxRowId[hammer], request.HammerItemId, 0, hammer, 0, 0, Posted: false, 0, 0L), hammerDef.PeriodMinutes));
			if (result.Status == ParsHammerStatus.Renewed)
			{
				session.SetBoxLimitTime(session.BoxRowId[target], result.NewLimitTime, result.PeriodStart);
				session.ClearBoxCell(hammer);
			}
			return result;
		}
		finally
		{
			gate.Release();
		}
	}

	private static bool BoxCellHolds(ClientSession session, byte cell, int itemId)
	{
		if (cell < session.BoxItems.Count && itemId != 0 && session.BoxItems[cell] == itemId)
		{
			return session.BoxRowId[cell] > 0;
		}
		return false;
	}

	public async Task<PostStampResult> SendPostAsync(ClientSession session, PostStampRequest request)
	{
		if (session.GameInfoId <= 0 || session.ActiveCharId <= 0 || request.CharacterId != session.ActiveCharId || request.StampSlot == request.ItemSlot || !BoxCellHolds(session, request.StampSlot, request.StampId) || !BoxCellHolds(session, request.ItemSlot, request.ItemId) || !PostStampRules.IsStamp(request.StampId))
		{
			return new PostStampResult(PostStampStatus.Failed, 0);
		}
		ItemDef item = FindItemDef(request.ItemId);
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			PostStampResult result = await _db.SendPostAsync(new PostStampCommand(session.GameInfoId, session.ActiveCharId, session.CharName, session.CharLevel, new StorageItem(session.BoxRowId[request.StampSlot], request.StampId, 0, request.StampSlot, 0, 0, Posted: false, 0, 0L), new StorageItem(session.BoxRowId[request.ItemSlot], request.ItemId, 0, request.ItemSlot, 0, 0, Posted: false, 0, 0L), item?.PostType ?? 0, request.Recipient, request.Note));
			if (result.Status == PostStampStatus.Sent)
			{
				session.ClearBoxCell(request.StampSlot);
				session.ClearBoxCell(request.ItemSlot);
			}
			return result;
		}
		finally
		{
			gate.Release();
		}
	}

	public async Task<PowerPackPurchaseResult> PurchasePowerPackAsync(ClientSession session)
	{
		if (session.GameInfoId <= 0 || session.Game == null)
		{
			return new PowerPackPurchaseResult(4);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			PowerPackPurchaseResult result = await _db.PurchasePowerPackAsync(session.GameInfoId, session.Game.Name, DateTime.Now);
			if (result.Status != 0)
			{
				return result;
			}
			session.Cash = checked((uint)result.Cash);
			session.PowerPackExpiresAt = result.Ends;
			session.LoginCharList = await BuildLoginCharListAsync(session);
			Log.Ok("shop", "[{0}] compró Power Pack ({1}); cash={2} vence={3:yyyy-MM-dd HH:mm}", session.Slot, PowerPackRules.Product(result.Extended), result.Cash, result.Ends);
			return result;
		}
		finally
		{
			gate.Release();
		}
	}

	public async Task<PowerUserPurchaseResult> PurchasePowerUserAsync(ClientSession session, byte mode, byte paymentType, ushort paymentValue)
	{
		CharacterPayment payment = BuildCharacterPayment(session, paymentType, paymentValue);
		if (session.GameInfoId <= 0 || session.ActiveCharId <= 0 || session.Game == null || payment == null || mode > 1)
		{
			return new PowerUserPurchaseResult(PowerUserPurchaseStatus.Failed);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		checked
		{
			try
			{
				int basePrice = ((mode == 0) ? PuConfig.Price : PuConfig.RenewalPrice);
				PowerUserPurchaseCommand request = new PowerUserPurchaseCommand(session.GameInfoId, session.Game.Name, mode, basePrice, PuConfig.BonusPoints, PuConfig.DurationDays, payment);
				PowerUserPurchaseResult result = await _db.PurchasePowerUserAsync(request);
				if (result.Status != 0)
				{
					return result;
				}
				if (payment.UsesCoupon)
				{
					session.ClearBoxCell((byte)payment.Slot);
				}
				session.Gold = (uint)result.Gold;
				session.Cash = (uint)result.Cash;
				session.PowerLevelPoint = (uint)result.PowerLevelPoints;
				session.PowerTimeMarker = result.PowerTimeMarker;
				session.PuExpiresAt = result.ExpiresAt;
				session.PuActive = true;
				session.ExpBonusActive = true;
				session.LoginCharList = await BuildLoginCharListAsync(session);
				Log.Ok("shop", "[{0}] comprou Power User modo={1}; cash={2} pontos={3} expira={4}", session.Slot, mode, result.Cash, result.PowerLevelPoints, result.ExpiresAt?.ToString("O") ?? "-");
				return result;
			}
			finally
			{
				gate.Release();
			}
		}
	}

	public async Task<StatAllocationResult> AllocateStatAsync(ClientSession session, byte statIndex, int amount = 1)
	{
		if (session.GameInfoId <= 0 || session.ActiveCharId <= 0)
		{
			return new StatAllocationResult(1, 0, 0, 0, 0);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			StatAllocationResult statAllocationResult = await _db.AllocateStatTransactionalAsync(session.GameInfoId, session.ActiveCharId, statIndex, amount);
			if (statAllocationResult.Status != 0)
			{
				return statAllocationResult;
			}
			session.Stats[statIndex] = statAllocationResult.Stat;
			session.CharLevelPoint = statAllocationResult.LevelPoints;
			session.PowerLevelPoint = statAllocationResult.PowerLevelPoints;
			Log.Ok("shop", "[{0}] stat {1} -> {2} (pedido {5}); levelPoints={3}, puPoints={4}, statBuff={6}", session.Slot, statIndex, statAllocationResult.Stat, statAllocationResult.LevelPoints, statAllocationResult.PowerLevelPoints, amount, statAllocationResult.StatBuff);
			return statAllocationResult;
		}
		finally
		{
			gate.Release();
		}
	}

	private async Task PowerUserExpirationLoopAsync(CancellationToken cancellationToken)
	{
		while (!cancellationToken.IsCancellationRequested)
		{
			try
			{
				await Task.Delay(TimeSpan.FromSeconds(5L), cancellationToken);
				await RefreshOnlinePowerUsersAsync();
			}
			catch (OperationCanceledException)
			{
				break;
			}
			catch (Exception ex2)
			{
				Log.Warn("shop", "vigencia online del Power User: {0}", ex2.Message);
			}
		}
	}

	private async Task RefreshOnlinePowerUsersAsync()
	{
		Dictionary<int, List<ClientSession>> dictionary = new Dictionary<int, List<ClientSession>>();
		foreach (ClientSession session in Sessions)
		{
			if (session.Connected && session.GameInfoId > 0)
			{
				if (!dictionary.TryGetValue(session.GameInfoId, out var value))
				{
					value = (dictionary[session.GameInfoId] = new List<ClientSession>());
				}
				value.Add(session);
			}
		}
		foreach (var (userId, sessions) in dictionary)
		{
			await RefreshOnlinePowerUserAsync(userId, sessions);
		}
	}

	private async Task RefreshOnlinePowerUserAsync(int userId, IReadOnlyList<ClientSession> sessions)
	{
		SemaphoreSlim gate = _characterLocks.GetOrAdd(userId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			DateTime? expiresAt = await _db.LoadPowerUserExpirationAsync(userId);
			DateTime now = DateTime.Now;
			foreach (ClientSession session in sessions)
			{
				session.RefreshPowerUserExpiration(expiresAt, now);
			}
		}
		finally
		{
			gate.Release();
		}
	}

	public Task<PresentPeekResult> PeekPresentAsync(ClientSession session, int? pendingId = null)
	{
		if (session.GameInfoId <= 0)
		{
			return Task.FromResult(new PresentPeekResult(PresentPeekStatus.Empty, 0, 0, 0, 0, 0, 0));
		}
		return _db.PeekPresentAsync(session.GameInfoId, pendingId);
	}

	public Task<PresentPageRows> LoadPresentPageAsync(ClientSession session, byte page)
	{
		if (session.GameInfoId <= 0)
		{
			return Task.FromResult(new PresentPageRows(Array.Empty<PresentPageRow>(), 0, 0, 0));
		}
		return _db.LoadPresentPageAsync(session.GameInfoId, page);
	}

	private int PresentUnits(int itemId)
	{
		if (!StorageEconomyRules.IsPotion(itemId))
		{
			return 1;
		}
		return Math.Max(1, FindItemDef(itemId)?.PurchaseQuantity ?? 1);
	}

	public async Task<PresentAcceptResult> AcceptPresentAsync(ClientSession session, int pendingId, ushort slot)
	{
		ClientSession session2 = session;
		if (session2.GameInfoId <= 0 || slot >= Math.Min(120, session2.BagCount * 30))
		{
			return new PresentAcceptResult(PresentAcceptStatus.SlotOccupied, 0, 0, 0, 0);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session2.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			PresentAcceptResult presentAcceptResult = await session2.AcceptPresentIntoStorageAsync(slot, (bool available) => _db.AcceptPresentAsync(session2.GameInfoId, pendingId, slot, available, firstOnly: true, PresentUnits));
			if (presentAcceptResult.Status != 0)
			{
				return presentAcceptResult;
			}
			Log.Ok("present", "[{0}] aceitou pending={1}, item={2}, box={3}", session2.Slot, pendingId, presentAcceptResult.ItemId, slot);
			return presentAcceptResult;
		}
		finally
		{
			gate.Release();
		}
	}

	public async Task<PresentAcceptResult> AcceptPresent925Async(ClientSession session, int pendingId)
	{
		ClientSession session2 = session;
		if (session2.GameInfoId <= 0)
		{
			return new PresentAcceptResult(PresentAcceptStatus.Empty, 0, 0, 0, 0);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session2.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			PresentAcceptResult presentAcceptResult = await session2.AcceptPresentIntoFreeCellAsync(Math.Min(120, session2.BagCount * 30), (ushort cell) => _db.AcceptPresentAsync(session2.GameInfoId, pendingId, cell, slotAvailable: true, firstOnly: false, PresentUnits));
			if (presentAcceptResult.Status == PresentAcceptStatus.Success)
			{
				Log.Ok("present", "[{0}] aceitou pending={1}, item={2}, box={3}", session2.Slot, pendingId, presentAcceptResult.ItemId, presentAcceptResult.Slot);
			}
			else
			{
				Log.Warn("present", "[{0}] pending={1} no aceptado: {2}", session2.Slot, pendingId, presentAcceptResult.Status);
			}
			return presentAcceptResult;
		}
		finally
		{
			gate.Release();
		}
	}

	public async Task<PresentDisposeResult> DisposePresentAsync(ClientSession session, int pendingId, bool firstOnly = true)
	{
		if (session.GameInfoId <= 0)
		{
			return new PresentDisposeResult(PresentDisposeStatus.Empty);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			PresentDisposeResult presentDisposeResult = await _db.DisposePresentAsync(session.GameInfoId, pendingId, firstOnly);
			if (presentDisposeResult.Status == PresentDisposeStatus.Success)
			{
				Log.Ok("present", "[{0}] descartou pending={1}", session.Slot, pendingId);
			}
			return presentDisposeResult;
		}
		finally
		{
			gate.Release();
		}
	}

	public void NotifyRandomPresents(ClientSession owner, int[]? itemIds)
	{
		if (itemIds == null || itemIds.Length == 0)
		{
			return;
		}
		byte[] plaintext = LobbyFrames.PresentNotification(itemIds, owner.UserId);
		foreach (ClientSession session in Sessions)
		{
			if (session.Connected)
			{
				session.SendEncryptedFrame(plaintext);
			}
		}
		Log.Info("present", "[{0}] notificou {1} random present(s) de la cuenta '{2}'", owner.Slot, itemIds.Length, owner.UserId);
	}

	public bool IsQuestScroll(int itemId)
	{
		return _questCatalog?.IsQuestScroll(itemId) ?? false;
	}

	private static long QuestClock()
	{
		return StageLevelFreePolicy.CurrentMinuteMarker(DateTime.Now);
	}

	public async Task LoadActiveQuestAsync(ClientSession session)
	{
		session.Quest = await _db.LoadActiveQuestAsync(session.ActiveCharId);
	}

	public async Task<QuestScrollOutcome> UseQuestScrollAsync(ClientSession session, byte cell, int itemId)
	{
		ClientSession session2 = session;
		ItemDef itemDef = FindItemDef(itemId);
		if (_questCatalog == null || itemDef == null || session2.ActiveCharId <= 0 || !BoxCellHolds(session2, cell, itemId) || (itemDef.Class & (1 << (int)session2.CharClass)) == 0)
		{
			return new QuestScrollOutcome(1);
		}
		long now = QuestClock();
		ActiveQuest? quest2 = session2.Quest;
		if (quest2.HasValue && !quest2.GetValueOrDefault().IsExpired(now))
		{
			return new QuestScrollOutcome(2);
		}
		int? num = QuestScrollRules.Pick(_questCatalog.ScrollEntriesFor(itemId), Random.Shared.Next);
		if (num.HasValue)
		{
			int valueOrDefault = num.GetValueOrDefault();
			QuestDefinition quest = _questCatalog.Find(valueOrDefault);
			if ((object)quest != null)
			{
				ActiveQuest registered = QuestProgressRules.Register(quest, now);
				QuestOwner owner = new QuestOwner(session2.GameInfoId, session2.ActiveCharId);
				switch (await UnderCharacterLockAsync(session2, () => _db.RegisterScrollQuestAsync(owner, StorageCell(session2, cell, itemId), registered, now)))
				{
				case QuestRegisterStatus.Ongoing:
					return new QuestScrollOutcome(2);
				default:
					return new QuestScrollOutcome(4);
				case QuestRegisterStatus.Registered:
					session2.Quest = registered;
					Log.Ok("quest", "[{0}] pergamino {1} -> misión {2} \"{3}\"", session2.Slot, itemId, quest.Id, quest.Description);
					return new QuestScrollOutcome(0, registered);
				}
			}
		}
		return new QuestScrollOutcome(1);
	}

	public async Task AdvanceQuestAsync(ClientSession session, QuestProgressEvent progress)
	{
		ClientSession session2 = session;
		if (_questCatalog == null)
		{
			return;
		}
		ActiveQuest? quest2 = session2.Quest;
		if (!quest2.HasValue)
		{
			return;
		}
		ActiveQuest valueOrDefault = quest2.GetValueOrDefault();
		QuestDefinition quest = _questCatalog.Find(valueOrDefault.QuestId);
		if ((object)quest == null || !QuestProgressRules.Matches(quest, progress))
		{
			return;
		}
		try
		{
			await UnderCharacterLockAsync(session2, async delegate
			{
				ActiveQuest? quest3 = session2.Quest;
				ActiveQuest advanced = default(ActiveQuest);
				int num2;
				if (quest3.HasValue)
				{
					ActiveQuest valueOrDefault2 = quest3.GetValueOrDefault();
					quest3 = QuestProgressRules.Advance(valueOrDefault2, quest, progress, QuestClock());
					int num;
					if (quest3.HasValue)
					{
						advanced = quest3.GetValueOrDefault();
						num = 1;
					}
					else
					{
						num = 0;
					}
					num2 = ((num == 0) ? 1 : 0);
				}
				else
				{
					num2 = 1;
				}
				bool flag = (byte)num2 != 0;
				if (!flag)
				{
					flag = !(await _db.SaveQuestProgressAsync(session2.ActiveCharId, advanced));
				}
				if (flag)
				{
					return false;
				}
				session2.Quest = advanced;
				session2.SendEncryptedFrame(QuestFrames925.Progress(advanced));
				Log.Info("quest", "[{0}] misión {1}: {2}/{3}", session2.Slot, quest.Id, advanced.Progress, advanced.Goal);
				return true;
			});
		}
		catch (Exception ex)
		{
			Log.Error("quest", "[{0}] progreso de misión {1}: {2}", session2.Slot, quest.Id, ex.Message);
		}
	}

	internal void CreditQuestKill(Field field, int victimSeat, int killerSeat)
	{
		if (QuestProgressRules.IsCreditedKill(field.Mode, victimSeat, killerSeat))
		{
			ClientSession clientSession = field.RecAt(killerSeat)?.Session;
			if (clientSession != null)
			{
				AdvanceQuestAsync(clientSession, QuestProgressEvent.Kill(field.Mode, clientSession.CharClass));
			}
		}
	}

	public Task<bool> AbandonQuestAsync(ClientSession session)
	{
		ClientSession session2 = session;
		return UnderCharacterLockAsync(session2, async delegate
		{
			bool flag = session2.ActiveCharId <= 0;
			if (!flag)
			{
				flag = !(await _db.AbandonQuestAsync(session2.ActiveCharId));
			}
			if (flag)
			{
				return false;
			}
			session2.Quest = null;
			return true;
		});
	}

	public Task<bool> ClaimQuestRewardAsync(ClientSession session)
	{
		ClientSession session2 = session;
		return UnderCharacterLockAsync(session2, async delegate
		{
			if (_questCatalog != null && session2.ActiveCharId > 0)
			{
				ActiveQuest? quest2 = session2.Quest;
				if (quest2.HasValue)
				{
					ActiveQuest valueOrDefault = quest2.GetValueOrDefault();
					if (valueOrDefault.IsAccomplished)
					{
						QuestDefinition quest = _questCatalog.Find(valueOrDefault.QuestId);
						if ((object)quest != null)
						{
							QuestPayout payout = BuildQuestPayout(session2, quest, QuestClock());
							uint goldAfter = checked(session2.Gold + payout.Gold);
							if (!(await _db.ClaimQuestRewardAsync(new QuestOwner(session2.GameInfoId, session2.ActiveCharId), valueOrDefault, payout)))
							{
								return false;
							}
							session2.Quest = null;
							session2.CharExp = payout.After.Exp;
							session2.CharLevel = payout.After.Level;
							session2.CharLevelPoint = payout.After.LevelPoint;
							session2.Gold = goldAfter;
							RecordAchievements(session2, AchievementRules.QuestCounters(quest.Type));
							return true;
						}
					}
				}
			}
			return false;
		});
	}

	private QuestPayout BuildQuestPayout(ClientSession session, QuestDefinition quest, long now)
	{
		ClientSession session2 = session;
		CharacterProgressionState characterProgressionState = CurrentProgression(session2);
		return new QuestPayout(After: CharacterProgression.Project(characterProgressionState, quest.Exp, (byte level) => LevelUpThreshold(session2.CharClass, level)), Presents: _questCatalog.RewardsFor(quest.Id).Select(delegate(QuestReward reward)
		{
			long num = QuestProgressRules.RewardLimitMarker(reward, now);
			byte level2 = checked((byte)Math.Max(reward.Level, RecordLevel925.InitialLevel(reward.ItemId)));
			return new QuestPresent(reward.ItemId, level2, num, (num > 0) ? now : 0, reward.Repost, reward.PostMessage);
		}).ToList(), Before: characterProgressionState, Gold: quest.Gold);
	}

	public static bool IsWalletItem(int itemId)
	{
		if (!RCashRules.IsRedeemable(itemId) && !RCashBagRules.IsBag(itemId))
		{
			return GoldBagRules.IsBag(itemId);
		}
		return true;
	}

	public async Task<RCashRedeemResult> RedeemRCashItemAsync(ClientSession session, byte cell, int itemId)
	{
		if (session.GameInfoId <= 0 || !BoxCellHolds(session, cell, itemId) || !IsWalletItem(itemId))
		{
			return new RCashRedeemResult(Success: false);
		}
		int? num = RCashRules.RedeemValue(itemId);
		RCashReward obj;
		if (!num.HasValue)
		{
			obj = (GoldBagRules.IsBag(itemId) ? new RCashReward(0, GoldBagRules.Roll(itemId, RCashBagRules.SecureUnit)) : RCashBagRules.Roll(itemId, RCashBagRules.SecureUnit));
		}
		else
		{
			int valueOrDefault = num.GetValueOrDefault();
			obj = new RCashReward(valueOrDefault, 0);
		}
		RCashReward reward = obj;
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		checked
		{
			try
			{
				RCashRedeemResult result = await _db.RedeemRCashItemAsync(session.GameInfoId, session.UserId, new StorageItem(session.BoxRowId[cell], itemId, 0, cell, 0, 0, Posted: false, 0, 0L), reward);
				if (result.Success)
				{
					session.ClearBoxCell(cell);
					session.Cash += (uint)result.Reward.RCash;
					session.Gold += (uint)result.Reward.Gold;
				}
				return result;
			}
			finally
			{
				gate.Release();
			}
		}
	}

	private void LoadDecomposeTable()
	{
		_decomposeTable = DecomposeTable925Loader.TryLoad();
		_developRecipes = DecomposeTable925Loader.TryLoadRecipes();
		Log.Ok("refine", "tabla de Decomposition: {0} filas, recetas de Develop: {1}", _decomposeTable.Count, _developRecipes.Count);
	}

	public async Task<byte> DevelopAsync(ClientSession session, int itemId)
	{
		ClientSession session2 = session;
		DevelopRecipe recipe = DevelopRules.Find(_developRecipes, itemId);
		if (session2.GameInfoId <= 0 || recipe == null || !_itemDefs.ContainsKey(itemId))
		{
			return 1;
		}
		RefineState refineState = await UnderCharacterLockAsync(session2, () => _db.ApplyRefineAsync(new RefineCommand(session2.GameInfoId, null, delegate(RefineState current, int _)
		{
			int[] array = DevelopRules.Spend(current.Materials, recipe);
			return (array == null) ? null : current with
			{
				Materials = array
			};
		}, recipe)));
		if (refineState == null)
		{
			return 1;
		}
		session2.Refine = refineState;
		return 0;
	}

	public async Task<RefineOutcome> DissolveAsync(ClientSession session, RefineItemRequest request)
	{
		ClientSession session2 = session;
		byte cell = request.Cell;
		if (session2.GameInfoId <= 0 || !BoxCellHolds(session2, cell, request.ItemId) || !_itemDefs.TryGetValue(request.ItemId, out ItemDef value))
		{
			return new RefineOutcome(1);
		}
		if (value.Undissolvable || SocketRules.IsGem(request.ItemId))
		{
			return new RefineOutcome(3);
		}
		int rowId = session2.BoxRowId[cell];
		RefineState refineState = await UnderCharacterLockAsync(session2, () => _db.ApplyRefineAsync(new RefineCommand(session2.GameInfoId, new StorageItem(rowId, request.ItemId, session2.BoxLevel[cell], cell, 0, 0, Posted: false, 0, 0L), (RefineState current, int level) => DissolveRules.Add(current, DissolveRules.PointsFor(request.ItemId, level)))));
		if (refineState == null)
		{
			return new RefineOutcome(1);
		}
		session2.Refine = refineState;
		session2.ClearBoxCell(cell);
		PendingRandomEnchant? pendingRandomEnchant = session2.PendingRandomEnchant;
		if (pendingRandomEnchant.HasValue && pendingRandomEnchant.GetValueOrDefault().RowId == rowId)
		{
			session2.PendingRandomEnchant = null;
		}
		RecordAchievement(session2, AchievementCounterKey.Of(50), 1L);
		return new RefineOutcome(0);
	}

	public async Task<RefineOutcome> RollRandomEnchantAsync(ClientSession session, RefineItemRequest request)
	{
		ClientSession session2 = session;
		byte cell = request.Cell;
		if (session2.GameInfoId <= 0 || !BoxCellHolds(session2, cell, request.ItemId) || !_itemDefs.TryGetValue(request.ItemId, out ItemDef def))
		{
			return new RefineOutcome(1);
		}
		if (!def.Enchantable)
		{
			return new RefineOutcome(4);
		}
		if (session2.Refine.Rolls <= 0)
		{
			return new RefineOutcome(3);
		}
		RefineState refineState = await UnderCharacterLockAsync(session2, () => _db.ApplyRefineAsync(new RefineCommand(session2.GameInfoId, null, (RefineState current, int _) => (current.Rolls <= 0) ? null : current with
		{
			Rolls = current.Rolls - 1
		})));
		if (refineState == null)
		{
			return new RefineOutcome(3);
		}
		int level = RandomEnchantRules.Roll(request.ItemId, session2.BoxLevel[cell], def.MaxEnchant, NextRoll());
		session2.Refine = refineState;
		session2.PendingRandomEnchant = new PendingRandomEnchant(session2.BoxRowId[cell], request.ItemId, level);
		return new RefineOutcome(0, level);
	}

	public async Task<RefineOutcome> DecideRandomEnchantAsync(ClientSession session, RefineItemRequest request)
	{
		ClientSession session2 = session;
		byte cell = request.Cell;
		PendingRandomEnchant? pending = session2.PendingRandomEnchant;
		if (session2.GameInfoId <= 0 || !pending.HasValue || !BoxCellHolds(session2, cell, request.ItemId) || session2.BoxRowId[cell] != pending.Value.RowId || pending.Value.ItemId != request.ItemId)
		{
			return new RefineOutcome(1);
		}
		StorageItem item = new StorageItem(pending.Value.RowId, request.ItemId, session2.BoxLevel[cell], cell, 0, 0, Posted: false, 0, 0L);
		if (!(await UnderCharacterLockAsync(session2, () => _db.SetStorageItemLevelAsync(session2.GameInfoId, item, pending.Value.Level))))
		{
			return new RefineOutcome(1);
		}
		session2.PendingRandomEnchant = null;
		session2.BoxLevel[cell] = pending.Value.Level;
		Log.Ok("refine", "[{0}] Random enchant fila={1} ({2}) +{3}->+{4}", session2.Slot, item.Id, item.ItemId, item.Level, pending.Value.Level);
		return new RefineOutcome(0, pending.Value.Level);
	}

	public async Task<DecomposeOutcome> OpenRandomMaterialAsync(ClientSession session, byte cell, int itemId)
	{
		ClientSession session2 = session;
		int[] none = new int[DecomposeRules.Materials.Length];
		DecomposeReward reward = RandomMaterialRules.Open(itemId, NextRoll(), NextRoll(), NextRoll());
		if (session2.GameInfoId <= 0 || reward == null || !BoxCellHolds(session2, cell, itemId))
		{
			return new DecomposeOutcome(1, none);
		}
		RefineState before = session2.Refine;
		RefineState refineState = await UnderCharacterLockAsync(session2, () => _db.ApplyRefineAsync(new RefineCommand(session2.GameInfoId, StorageCell(session2, cell, itemId), delegate(RefineState current, int _)
		{
			before = current;
			return current with
			{
				Materials = DecomposeRules.Add(current.Materials, reward)
			};
		})));
		if (refineState == null)
		{
			return new DecomposeOutcome(1, none);
		}
		session2.Refine = refineState;
		int[] gained = new int[none.Length];
		for (int j = 0; j < gained.Length; j++)
		{
			gained[j] = refineState.Materials[j] - before.Materials[j];
		}
		Log.Ok("refine", "[{0}] Random Material {1}: +{2}", session2.Slot, itemId, string.Join(" ", from i in Enumerable.Range(0, gained.Length)
			where gained[i] > 0
			select $"{DecomposeRules.Materials[i]}x{gained[i]}"));
		return new DecomposeOutcome(0, gained);
	}

	public async Task<DecomposeOutcome> DecomposeAsync(ClientSession session, RefineItemRequest request)
	{
		ClientSession session2 = session;
		byte cell = request.Cell;
		int[] none = new int[DecomposeRules.Materials.Length];
		if (session2.GameInfoId <= 0 || !BoxCellHolds(session2, cell, request.ItemId) || !_itemDefs.TryGetValue(request.ItemId, out ItemDef value))
		{
			return new DecomposeOutcome(1, none);
		}
		DecomposeReward reward = DecomposeRules.Pick(_decomposeTable, NextRoll());
		if (value.Undissolvable || reward == null)
		{
			return new DecomposeOutcome(3, none);
		}
		int rowId = session2.BoxRowId[cell];
		RefineState before = session2.Refine;
		RefineState refineState = await UnderCharacterLockAsync(session2, () => _db.ApplyRefineAsync(new RefineCommand(session2.GameInfoId, new StorageItem(rowId, request.ItemId, session2.BoxLevel[cell], cell, 0, 0, Posted: false, 0, 0L), delegate(RefineState current, int _)
		{
			before = current;
			return current with
			{
				Materials = DecomposeRules.Add(current.Materials, reward)
			};
		})));
		if (refineState == null)
		{
			return new DecomposeOutcome(1, none);
		}
		session2.Refine = refineState;
		session2.ClearBoxCell(cell);
		PendingRandomEnchant? pendingRandomEnchant = session2.PendingRandomEnchant;
		if (pendingRandomEnchant.HasValue && pendingRandomEnchant.GetValueOrDefault().RowId == rowId)
		{
			session2.PendingRandomEnchant = null;
		}
		int[] array = new int[none.Length];
		for (int i = 0; i < array.Length; i++)
		{
			array[i] = refineState.Materials[i] - before.Materials[i];
		}
		return new DecomposeOutcome(0, array);
	}

	public bool TryGetRoomInfo(int fieldId, out FieldRoomInfoSnapshot snapshot)
	{
		int num = Math.Clamp(_cfg.MaxField, 1, 65536);
		if (fieldId < 0 || fieldId >= num)
		{
			snapshot = null;
			return false;
		}
		Field field = GetField(fieldId);
		if (field == null)
		{
			snapshot = FieldRoomInfoSnapshot.Empty((ushort)fieldId);
			return true;
		}
		lock (field.SyncRoot)
		{
			snapshot = FieldRoomInfoSnapshot.From(field);
		}
		return true;
	}

	public async Task<SocketOutcome> ApplySocketAsync(ClientSession session, SocketRequest request)
	{
		ClientSession session2 = session;
		byte tool = request.ToolSlot;
		byte target = request.TargetSlot;
		int toolId = ((tool < session2.BoxItems.Count) ? session2.BoxItems[tool] : 0);
		SocketOutcome rejected = new SocketOutcome(2, (ushort)((uint)toolId & 0xFFFFu), Consumed: false);
		if (session2.GameInfoId <= 0 || !DistinctCells(tool, target) || !BoxCellLive(session2, tool) || !BoxCellLive(session2, target) || FindItemDef(session2.BoxItems[target]) == null || SocketRules.IsGem(session2.BoxItems[target]))
		{
			return rejected;
		}
		int rowId = session2.BoxRowId[target];
		SocketDecision? decision = SocketRules.Decide(toolId, session2.RowSockets(rowId) ?? new ushort[6], request.Index, NextRoll());
		if (!decision.HasValue)
		{
			return rejected;
		}
		ushort[] array = await UnderCharacterLockAsync(session2, () => _db.ApplySocketAsync(new SocketCommand(session2.GameInfoId, new StorageItem(session2.BoxRowId[tool], toolId, 0, tool, 0, 0, Posted: false, 0, 0L), new StorageItem(rowId, session2.BoxItems[target], 0, target, 0, 0, Posted: false, 0, 0L), request.Index, decision.Value)));
		if (array == null)
		{
			return rejected;
		}
		session2.SetRowSockets(rowId, array);
		session2.ClearBoxCell(tool);
		return new SocketOutcome(decision.Value.Result, decision.Value.Value, Consumed: true);
	}

	internal IReadOnlyList<int> StageDropPool(byte stageId)
	{
		return _eventRulesCatalog?.StageRewards.FirstOrDefault((StageRewardDefinition rule) => rule.MapId == stageId)?.ItemIds.Where((int itemId) => FindItemDef(itemId) != null).ToList() ?? new List<int>();
	}

	internal void OnStageBossKilled(ClientSession session, StageBossKillReport report)
	{
		Field field = GetField(session.FieldId);
		if (field == null || field.Mode != 0 || session.StageRunId == Guid.Empty || session.ActiveStageId != field.MapId)
		{
			return;
		}
		if (StageDropPool(field.MapId).Count == 0)
		{
			Log.Debug("stage", "[{0}] boss con premio en el stage {1}: sin tabla de premios", session.Slot, field.MapId);
			return;
		}
		int num = EventPercentages.BossBoxChance ?? _cfg.StageBossBoxChancePercent;
		if (!StageDropRules.Drops(num, RCashBagRules.SecureUnit))
		{
			Log.Info("stage", "[{0}] stage {1}: boss sin caja (probabilidad {2}%)", session.Slot, field.MapId, num);
			return;
		}
		uint num2 = (uint)Interlocked.Increment(ref _stageDropSequence);
		if (session.StageDrops.Add(num2))
		{
			session.SendMessage(343, StageDropFrames925.BoxPayload(num2, report));
			Log.Info("stage", "[{0}] stage {1}: caja {2} en ({3:F1}, {4:F1}, {5:F1})", session.Slot, field.MapId, num2, report.X, report.Y, report.Z);
		}
	}

	public async Task ClaimStageDropAsync(ClientSession session, uint id)
	{
		ClientSession session2 = session;
		Field field = GetField(session2.FieldId);
		if (field == null || session2.GameInfoId <= 0 || !session2.StageDrops.Take(id))
		{
			return;
		}
		int? num = StageDropRules.Pick(StageDropPool(field.MapId), RCashBagRules.SecureUnit);
		if (num.HasValue)
		{
			int itemId = num.GetValueOrDefault();
			if (!(await UnderCharacterLockAsync(session2, () => _db.PostPresentAsync(session2.GameInfoId, itemId, "stage"))))
			{
				session2.StageDrops.Add(id);
				return;
			}
			field.BroadcastFieldPlaying(344, StageDropFrames925.NoticePayload(session2.FieldSeat, id, (ushort)itemId));
			Log.Ok("stage", "[{0}] stage {1}: caja {2} abierta, objeto {3} al correo", session2.Slot, field.MapId, id, itemId);
		}
	}

	public byte? StageMaxPlayers(byte stageId)
	{
		if (!_stageCatalog.TryGet(stageId, out var stage))
		{
			return null;
		}
		return stage.MaxCharacters;
	}

	internal bool StageUsesTicket(byte stageId)
	{
		return _stageCatalog.UsesTicket(stageId);
	}

	internal string? StageStartDenial(Field field, IReadOnlyList<ClientSession> players)
	{
		if (field.Mode != 0)
		{
			return null;
		}
		if (!_stageCatalog.TryGet(field.MapId, out var _))
		{
			return $"El stage {field.MapId} no está disponible.";
		}
		int num = _stageCatalog.MinPlayers(field.MapId);
		if (players.Count < num)
		{
			return $"Este stage necesita al menos {num} jugador(es).";
		}
		foreach (ClientSession player in players)
		{
			bool levelFree = StageLevelFreePolicy.IsActive(player.StageLevelFreeMarker, DateTime.Now);
			if (!_stageCatalog.CanEnter(field.MapId, player.CharLevel, players.Count, levelFree))
			{
				return player.CharName + " no cumple el nivel o el número de jugadores del stage.";
			}
		}
		return null;
	}

	internal Task<bool[]?> TakeStageTicketsAsync(IReadOnlyList<ClientSession> players)
	{
		WorldDatabase db = _db;
		List<int> list = new List<int>();
		list.AddRange(players.Select((ClientSession player) => player.GameInfoId));
		return db.TakeTicketsAsync(new _003C_003Ez__ReadOnlyList<int>(list), DailyTicketRules.Today());
	}

	internal Task GiveBackStageTicketsAsync(IReadOnlyList<ClientSession> players, bool[] fromFree)
	{
		WorldDatabase db = _db;
		List<int> list = new List<int>();
		list.AddRange(players.Select((ClientSession player) => player.GameInfoId));
		return db.GiveBackTicketsAsync(new _003C_003Ez__ReadOnlyList<int>(list), fromFree);
	}

	public ushort? StageDurationSeconds(byte stageId)
	{
		if (!_stageCatalog.TryGetContent(stageId, out StageContentDefinition content))
		{
			return null;
		}
		return content.TimeLimitSeconds;
	}

	internal StageReward? CalculateStageReward(byte stageId, byte rank, byte previousBestRank)
	{
		if (!_stageCatalog.TryGetContent(stageId, out StageContentDefinition content))
		{
			return null;
		}
		return StageRewardPolicy.Calculate(content, rank, previousBestRank);
	}

	public StageResultReport? BuildStageResult925(ClientSession session, byte reportedStage, byte reportedRank, uint reportedExp, uint reportedGold)
	{
		if (!_stageCatalog.TryGetContent(reportedStage, out StageContentDefinition content))
		{
			Log.Warn("stage", "[{0}] 0x53 v925: contenido ausente para stage={1}", session.Slot, reportedStage);
			return null;
		}
		if (!AdoptStageRun925(session, reportedStage))
		{
			return null;
		}
		byte? b = ResolveStageRank925(session, content, reportedRank, reportedExp, reportedGold);
		if (b.HasValue)
		{
			byte valueOrDefault = b.GetValueOrDefault();
			StageReward? stageReward = StageBaseReward(content, valueOrDefault, session.StageRunPreviousBestRank);
			if (stageReward.HasValue)
			{
				StageReward valueOrDefault2 = stageReward.GetValueOrDefault();
				IReadOnlyList<EquippedCellState> equippedCellStates = session.GetEquippedCellStates();
				uint[] array = new uint[3];
				for (int i = 0; i < array.Length; i++)
				{
					int num;
					if (i < equippedCellStates.Count && equippedCellStates[i].RowId > 0)
					{
						int itemId = equippedCellStates[i].ItemId;
						num = ((itemId >= 8000 && itemId < 9000) ? 1 : 0);
					}
					else
					{
						num = 0;
					}
					bool equipped = (byte)num != 0;
					array[i] = StageRewardPolicy.CellExp(valueOrDefault2.Exp, equipped, session.ExpBonusActive);
				}
				return new StageResultReport(reportedStage, valueOrDefault, Array.Empty<ushort>(), valueOrDefault2.Exp, valueOrDefault2.Gold, array[0], array[1], array[2]);
			}
			Log.Warn("stage", "[{0}] 0x53 v925: stage={1} rank={2} sin premio configurado (goal {3})", session.Slot, reportedStage, valueOrDefault, content.Goal);
			return null;
		}
		return null;
	}

	private byte? ResolveStageRank925(ClientSession session, StageContentDefinition content, byte reportedRank, uint reportedExp, uint reportedGold)
	{
		if (ChaosDungeonRules.IsChaosGoal(content.Goal))
		{
			return ChaosDungeonRules.ResolveRank(ChaosDungeon, content.Id, reportedRank);
		}
		if (reportedRank >= 1 && reportedRank <= 5)
		{
			return reportedRank;
		}
		byte b = 0;
		foreach (StageRankDefinition rank in content.Ranks)
		{
			if (rank.Exp == reportedExp || rank.Gold == reportedGold)
			{
				b = rank.Rank;
				break;
			}
		}
		if ((b < 1 || b > 5) ? true : false)
		{
			Log.Warn("stage", "[{0}] 0x53 v925: rank reportado {1} fuera de 1..5 y no deducible (exp={2} gold={3})", session.Slot, reportedRank, reportedExp, reportedGold);
			return null;
		}
		Log.Warn("stage", "[{0}] 0x53 v925: rank reportado {1} -> deducido {2} por exp={3}/gold={4}", session.Slot, reportedRank, b, reportedExp, reportedGold);
		return b;
	}

	public bool BeginStageRun(ClientSession session, Field field)
	{
		if (field.Mode != 0 || field.MatchId == Guid.Empty)
		{
			return false;
		}
		bool flag = StageLevelFreePolicy.IsActive(session.StageLevelFreeMarker, DateTime.Now);
		if (!_stageCatalog.CanEnter(field.MapId, session.CharLevel, field.Count, flag))
		{
			Log.Warn("stage", "[{0}] entrada negada: stage={1} level={2} players={3} levelFree={4}", session.Slot, field.MapId, session.CharLevel, field.Count, flag);
			Log.Warn("stage", "[{0}] v925 dentro de un stage fuera de nivel; se abre la run igual", session.Slot);
		}
		if (!_stageCatalog.TryGetContent(field.MapId, out StageContentDefinition content))
		{
			Log.Warn("stage", "[{0}] conteúdo versionado ausente: stage={1}", session.Slot, field.MapId);
			session.FinishStageRun();
			return false;
		}
		byte previousBestRank = 0;
		if (session.StageRanks == null || field.MapId >= session.StageRanks.Length)
		{
			Log.Warn("stage", "[{0}] ranks no cargados: stage={1}", session.Slot, field.MapId);
		}
		else
		{
			previousBestRank = session.StageRanks[field.MapId];
		}
		field.RoundDurationSec = content.TimeLimitSeconds;
		session.BeginStageRun(field.MatchId, field.MapId, previousBestRank);
		Log.Ok("stage", "[{0}] run {1} iniciado: stage={2} players={3} duration={4}s goal={5}", session.Slot, field.MatchId.ToString("N"), field.MapId, field.Count, content.TimeLimitSeconds, content.Goal);
		return true;
	}

	private bool AdoptStageRun925(ClientSession session, byte stageId)
	{
		Field field = GetField(session.FieldId);
		if (field == null)
		{
			Log.Warn("stage", "[{0}] 0x53 v925: la sesion no tiene field activo", session.Slot);
			return false;
		}
		if (session.StageRunId != Guid.Empty && session.ActiveStageId == stageId)
		{
			return true;
		}
		byte b = 0;
		if (session.StageRanks != null && stageId < session.StageRanks.Length)
		{
			b = session.StageRanks[stageId];
		}
		Guid runId = ((field.MatchId != Guid.Empty) ? field.MatchId : Guid.NewGuid());
		if (session.StageRunId != Guid.Empty)
		{
			Log.Warn("stage", "[{0}] 0x53 v925: run {1} de stage {2} reemplazada por la reportada {3}", session.Slot, session.StageRunId.ToString("N"), session.ActiveStageId, stageId);
		}
		session.BeginStageRun(runId, stageId, b);
		session.MarkStageRunCleared();
		Log.Info("stage", "[{0}] 0x53 v925: run {1} adoptada en stage={2} (mejor previo {3})", session.Slot, runId.ToString("N"), stageId, b);
		return true;
	}

	public IReadOnlyList<ClientSession>? MarkStageClear(ClientSession session)
	{
		Field field = GetField(session.FieldId);
		if (field == null || field.Mode != 0 || field.MatchId != session.StageRunId || field.MapId != session.ActiveStageId)
		{
			return null;
		}
		lock (field.SyncRoot)
		{
			PlayerRec playerRec = field.FindRec(session);
			if (playerRec == null || playerRec.Slot != field.MasterSlot)
			{
				return null;
			}
			List<ClientSession> list = new List<ClientSession>();
			PlayerRec[] slots = field.Slots;
			foreach (PlayerRec obj in slots)
			{
				ClientSession session2 = obj.Session;
				if (obj.Playing && session2 != null)
				{
					if (session2.StageRunId != field.MatchId || session2.ActiveStageId != field.MapId)
					{
						return null;
					}
					list.Add(session2);
				}
			}
			if (list.Count == 0 || !field.ApplyStageClear(playerRec.Slot))
			{
				return null;
			}
			foreach (ClientSession item in list)
			{
				item.MarkStageRunCleared();
			}
			return list;
		}
	}

	public async Task<StageSettlementResult> ApplyStageResult925Async(ClientSession session, StageResultReport report)
	{
		StageSettlementResult result = await ApplyStageResultCoreAsync(session, report);
		if (result.Status == StageSettlementStatus.Applied)
		{
			RecordAchievements(session, AchievementRules.StageRankCounter(report.StageId, report.Rank));
		}
		if (result.Status == StageSettlementStatus.Applied && report.Rank == 5)
		{
			await AdvanceQuestAsync(session, QuestProgressEvent.StageRankS(report.StageId));
		}
		return result;
	}

	private async Task<StageSettlementResult> ApplyStageResultCoreAsync(ClientSession session, StageResultReport report)
	{
		ClientSession session2 = session;
		CharacterProgressionState state = CurrentProgression(session2);
		if (!CanSettleStage(session2, report))
		{
			return FailedStageResult(state);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session2.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			uint appliedExp = session2.RewardBonusExp(report.ReportedExp);
			uint appliedGold = session2.RewardBonusGold(report.ReportedGold);
			uint[] array = new uint[3] { report.CellExpSlot1, report.CellExpSlot2, report.CellExpSlot3 };
			long nowMarker = StageLevelFreePolicy.CurrentMinuteMarker(DateTime.Now);
			for (int i = 0; i < array.Length; i++)
			{
				array[i] = TimedEffectRules.CellExp(array[i], session2.Effects, nowMarker);
			}
			IReadOnlyList<CellProgressionChange> cells = session2.StageRunCellChanges ?? ProjectCells(session2, array, uint.MaxValue);
			CharacterProgressionState characterProgressionState = CurrentProgression(session2);
			CharacterProgressionState after = CharacterProgression.Project(characterProgressionState, appliedExp, (byte level) => LevelUpThreshold(session2.CharClass, level));
			uint goldAfter = checked(session2.Gold + appliedGold);
			StageRunIdentity identity = new StageRunIdentity(session2.StageRunId, session2.ActiveCharId, session2.GameInfoId, session2.ActiveStageId);
			StageResultAward award = new StageResultAward(report.Rank, report.ReportedExp, report.ReportedGold, report.CellExpSlot1, report.CellExpSlot2, report.CellExpSlot3, appliedExp, appliedGold);
			StageSettlementResult result = await _db.SettleStageResultAsync(new StageSettlementRequest(identity, award, characterProgressionState, after, session2.Gold, goldAfter)
			{
				Cells = cells
			});
			if (result.Status == StageSettlementStatus.Failed)
			{
				return result;
			}
			session2.CharExp = result.Progression.Exp;
			session2.CharLevel = result.Progression.Level;
			session2.CharLevelPoint = result.Progression.LevelPoint;
			session2.Gold = result.Gold;
			if (result.Status == StageSettlementStatus.Applied)
			{
				session2.StageRunCellChanges = cells;
				session2.ApplyCellProgression(cells);
			}
			if (session2.StageRanks != null && report.StageId < session2.StageRanks.Length)
			{
				session2.StageRanks[report.StageId] = result.BestRank;
			}
			Log.Ok("stage", "[{0}] run {1} {2}: stage={3} rank={4} exp=+{5} gold=+{6}", session2.Slot, session2.StageRunId.ToString("N"), result.Status, report.StageId, result.BestRank, appliedExp, appliedGold);
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("stage", "[{0}] settlement falló: {1}", session2.Slot, ex.Message);
			return FailedStageResult(CurrentProgression(session2));
		}
		finally
		{
			gate.Release();
		}
	}

	private bool CanSettleStage(ClientSession session, StageResultReport report)
	{
		if (GetField(session.FieldId) == null || !_stageCatalog.TryGetContent(report.StageId, out StageContentDefinition content))
		{
			return false;
		}
		bool flag = session.StageRunId == Guid.Empty || report.StageId != session.ActiveStageId;
		if (!flag)
		{
			byte rank = report.Rank;
			bool flag2 = ((rank < 1 || rank > 5) ? true : false);
			flag = flag2;
		}
		if (flag || report.MapSlots.Count >= 5)
		{
			return false;
		}
		return MatchesStageReward(session, content, report);
	}

	private bool MatchesStageReward(ClientSession session, StageContentDefinition content, StageResultReport report)
	{
		StageReward? stageReward = StageBaseReward(content, report.Rank, session.StageRunPreviousBestRank);
		if (stageReward.HasValue)
		{
			StageReward valueOrDefault = stageReward.GetValueOrDefault();
			if (report.ReportedExp == valueOrDefault.Exp && report.ReportedGold == valueOrDefault.Gold)
			{
				IReadOnlyList<EquippedCellState> equippedCellStates = session.GetEquippedCellStates();
				uint[] array = new uint[3] { report.CellExpSlot1, report.CellExpSlot2, report.CellExpSlot3 };
				for (int i = 0; i < array.Length; i++)
				{
					int num;
					if (equippedCellStates[i].RowId > 0)
					{
						int itemId = equippedCellStates[i].ItemId;
						num = ((itemId >= 8000 && itemId < 9000) ? 1 : 0);
					}
					else
					{
						num = 0;
					}
					bool equipped = (byte)num != 0;
					if (array[i] != StageRewardPolicy.CellExp(valueOrDefault.Exp, equipped, session.ExpBonusActive))
					{
						return false;
					}
				}
				foreach (ushort mapSlot in report.MapSlots)
				{
					if (mapSlot >= MaxUser)
					{
						return false;
					}
				}
				return true;
			}
		}
		return false;
	}

	private static StageSettlementResult FailedStageResult(CharacterProgressionState state)
	{
		return new StageSettlementResult(StageSettlementStatus.Failed, state.Level, state, 0u, 0);
	}

	public async Task<StatExtensionUseResult> UseStatExtensionAsync(ClientSession session, byte cell)
	{
		if (session.GameInfoId <= 0 || session.ActiveCharId <= 0 || cell >= session.BoxItems.Count || session.BoxRowId[cell] <= 0)
		{
			return new StatExtensionUseResult(StatExtensionUseStatus.Failed);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			StatExtensionUseResult statExtensionUseResult = await _db.UseStatExtensionAsync(session.GameInfoId, session.ActiveCharId, session.BoxRowId[cell]);
			if (statExtensionUseResult.Status == StatExtensionUseStatus.Success)
			{
				Log.Ok("shop", "[{0}] Stat extension en casilla {1}: personaje={2} vence={3}", session.Slot, cell, session.ActiveCharId, statExtensionUseResult.Expiry);
			}
			return statExtensionUseResult;
		}
		finally
		{
			gate.Release();
		}
	}

	public async Task<StoragePurchaseResult> PurchaseStorageAsync(ClientSession session, StoragePurchaseIntent intent)
	{
		CharacterPayment payment = BuildCharacterPayment(session, intent.PaymentType, intent.PaymentValue);
		if (session.GameInfoId <= 0 || session.ActiveCharId <= 0 || string.IsNullOrEmpty(session.UserId) || payment == null)
		{
			return new StoragePurchaseResult(StorageMutationStatus.Failed);
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			IReadOnlyList<int> readOnlyList = ExpandSetMembers(intent.ItemId);
			if (readOnlyList.Count == 0)
			{
				readOnlyList = new int[1] { intent.ItemId };
			}
			if (IsSet(intent.ItemId))
			{
				readOnlyList = new int[1] { intent.ItemId };
			}
			if (StorageEconomyRules.IsPotion(intent.ItemId))
			{
				int num = FindItemDef(intent.ItemId)?.PurchaseQuantity ?? 1;
				if (num < 1 || num > 999)
				{
					return new StoragePurchaseResult(StorageMutationStatus.Failed);
				}
				int[] array = new int[num];
				Array.Fill(array, intent.ItemId);
				readOnlyList = array;
			}
			if (intent.Quantity > 1 && readOnlyList.Count == 1)
			{
				readOnlyList = Enumerable.Repeat(intent.ItemId, intent.Quantity).ToArray();
			}
			bool toPost = intent.LimitedSale != null;
			if (!toPost && OnePlusOneApplies(intent.ItemId, intent.PayGold))
			{
				IReadOnlyList<int> readOnlyList2 = readOnlyList;
				IReadOnlyList<int> readOnlyList3 = readOnlyList;
				int num2 = 0;
				int[] array2 = new int[readOnlyList2.Count + readOnlyList3.Count];
				foreach (int item in readOnlyList2)
				{
					array2[num2] = item;
					num2++;
				}
				foreach (int item2 in readOnlyList3)
				{
					array2[num2] = item2;
					num2++;
				}
				readOnlyList = new global::_003C_003Ez__ReadOnlyArray<int>(array2);
			}
			StorageGrant[] grants = ((!toPost) ? PlanStorageGrants(session, readOnlyList) : new StorageGrant[1]
			{
				new StorageGrant(intent.ItemId, null)
			});
			if (grants == null)
			{
				return new StoragePurchaseResult(StorageMutationStatus.NoSpace);
			}
			if (!toPost)
			{
				ApplyShopExpiry(grants, intent.PayGold);
			}
			StoragePurchaseResult storagePurchaseResult = await _db.PurchaseStorageAsync(new StoragePurchaseCommand(session.GameInfoId, session.UserId, session.ActiveCharId, session.CharClass, intent.ItemId, intent.PayGold, intent.BasePrice, StorageCapacity(session), payment, grants, intent.LimitedSale));
			if (storagePurchaseResult.Status != 0)
			{
				return storagePurchaseResult;
			}
			for (int i = 0; i < grants.Length; i++)
			{
				if (toPost)
				{
					break;
				}
				session.ApplyStorageGrant(grants[i].ItemId, grants[i].Cell.Value, RecordLevel925.InitialLevel(grants[i].ItemId), storagePurchaseResult.RowIds[i]);
				session.SetBoxLimitTime(storagePurchaseResult.RowIds[i], grants[i].LimitTime, grants[i].PeriodStart);
			}
			checked
			{
				if (payment.UsesCoupon)
				{
					session.ClearBoxCell((byte)payment.Slot);
				}
				if (intent.PayGold)
				{
					session.Gold = (uint)storagePurchaseResult.Balance;
				}
				else
				{
					session.Cash = (uint)storagePurchaseResult.Balance;
				}
				NotifyRandomPresents(session, storagePurchaseResult.Presents);
				Log.Ok("shop", "[{0}] compra commitada item={1}, grants={2}, {3}={4}", session.Slot, intent.ItemId, grants.Length, intent.PayGold ? "gold" : "cash", storagePurchaseResult.Balance);
				return storagePurchaseResult;
			}
		}
		finally
		{
			gate.Release();
		}
	}

	public async Task<int> UnpackStorageSetAsync(ClientSession session, byte cell, int itemId, IReadOnlyList<int> members)
	{
		if (session.GameInfoId <= 0 || cell >= session.BoxItems.Count)
		{
			return 0;
		}
		if (session.BoxItems[cell] != itemId || session.BoxRowId[cell] <= 0)
		{
			return 0;
		}
		if (members.Count != 6)
		{
			return 0;
		}
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			int num = await _db.UnpackSetInStorageAsync(session.GameInfoId, new StorageItem(session.BoxRowId[cell], itemId, session.BoxLevel[cell], cell, 0, 0, Posted: false, 0, 0L), members, StorageCapacity(session));
			if (num > 0)
			{
				Log.Ok("shop", "[{0}] set {1} abierto en casilla {2}: {3} piezas", session.Slot, itemId, cell, num);
			}
			return num;
		}
		finally
		{
			gate.Release();
		}
	}

	public async Task<StorageSaleResult> SellStorageAsync(ClientSession session, byte slot)
	{
		if (session.GameInfoId <= 0 || slot >= session.BoxItems.Count)
		{
			return new StorageSaleResult(StorageMutationStatus.Failed, 0, 0, 0, 0, 0L);
		}
		int itemId = session.BoxItems[slot];
		int rowId = session.BoxRowId[slot];
		bool stack = StorageEconomyRules.IsPotion(itemId);
		if (itemId == 0 || (rowId <= 0 && !stack))
		{
			return new StorageSaleResult(StorageMutationStatus.Failed, 0, 0, 0, 0, 0L);
		}
		int price = StorageEconomyRules.SellPrice(FindItemDef(itemId), itemId);
		SemaphoreSlim gate = _characterLocks.GetOrAdd(session.GameInfoId, (int _) => new SemaphoreSlim(1, 1));
		await gate.WaitAsync();
		try
		{
			StorageSaleResult storageSaleResult = await _db.SellStorageAsync(new StorageSaleCommand(session.GameInfoId, session.ActiveCharId, rowId, itemId, slot, stack, price));
			if (storageSaleResult.Status != 0)
			{
				return storageSaleResult;
			}
			session.ClearBoxCell(slot);
			session.Gold = checked((uint)storageSaleResult.Gold);
			Log.Ok("shop", "[{0}] venda commitada slot={1}, item={2}, gold+={3}", session.Slot, slot, itemId, price);
			return storageSaleResult;
		}
		finally
		{
			gate.Release();
		}
	}

	private void ApplyShopExpiry(StorageGrant[] grants, bool payGold)
	{
		long nowMarker = StageLevelFreePolicy.CurrentMinuteMarker(DateTime.Now);
		for (int i = 0; i < grants.Length; i++)
		{
			ItemDef itemDef = FindItemDef(grants[i].ItemId);
			if (itemDef != null)
			{
				var (num, periodStart) = ShopDurationRules.Expiry(itemDef.Type, payGold ? itemDef.GoldDays : itemDef.CashDays, nowMarker);
				if (num > 0)
				{
					grants[i] = grants[i]with
					{
						LimitTime = num,
						PeriodStart = periodStart
					};
				}
			}
		}
	}

	private StorageGrant[]? PlanStorageGrants(ClientSession session, IReadOnlyList<int> itemIds)
	{
		bool[] array = new bool[StorageCapacity(session)];
		for (int i = 0; i < array.Length; i++)
		{
			array[i] = session.BoxItems[i] != 0;
		}
		Dictionary<int, int> dictionary = new Dictionary<int, int>();
		StorageGrant[] array2 = new StorageGrant[itemIds.Count];
		for (int j = 0; j < itemIds.Count; j++)
		{
			int num = itemIds[j];
			int value = -1;
			if (StorageEconomyRules.IsPotion(num))
			{
				value = session.BoxItems.IndexOf(num);
				if (value < 0 && !dictionary.TryGetValue(num, out value))
				{
					value = -1;
				}
			}
			if (value < 0)
			{
				value = Array.FindIndex(array, (bool used) => !used);
				if (value < 0)
				{
					return null;
				}
				array[value] = true;
				if (StorageEconomyRules.IsPotion(num))
				{
					dictionary[num] = value;
				}
			}
			array2[j] = new StorageGrant(num, value);
		}
		return array2;
	}

	private static int StorageCapacity(ClientSession session)
	{
		return Math.Clamp(session.BagCount * 30, 30, 120);
	}

	public static bool IsEffectItem(int itemId)
	{
		if (!(TimedEffectRules.Product(itemId) != null) && !EventTicketRules.Amount(itemId).HasValue && !ExpBagRules.Amount(itemId).HasValue && !EventPointBagRules.Max(itemId).HasValue)
		{
			return itemId == 10165;
		}
		return true;
	}

	public async Task<ConsumeResult> UseEnchant20Async(ClientSession session, byte cell, int itemId)
	{
		ClientSession session2 = session;
		if (itemId != 10165 || !BoxCellHolds(session2, cell, itemId))
		{
			return default(ConsumeResult);
		}
		ItemDef itemDef = FindItemDef(itemId);
		int minutes = Enchant20Rules.Minutes(itemDef?.PeriodMinutes ?? 0, (itemDef != null) ? Math.Max(itemDef.CashDays, itemDef.EventDays) : 0);
		return await UnderCharacterLockAsync(session2, () => _db.UseEnchant20Async(session2.GameInfoId, StorageCell(session2, cell, itemId), minutes));
	}

	public async Task<ConsumeResult> UseTimedEffectAsync(ClientSession session, byte cell, int itemId)
	{
		ClientSession session2 = session;
		TimedEffectProduct product = TimedEffectRules.Product(itemId);
		if (product == null || session2.ActiveCharId <= 0 || !BoxCellHolds(session2, cell, itemId))
		{
			return default(ConsumeResult);
		}
		ConsumeResult result = await UnderCharacterLockAsync(session2, () => _db.UseTimedEffectAsync(session2.GameInfoId, session2.ActiveCharId, StorageCell(session2, cell, itemId), product));
		if (result.Success)
		{
			session2.Effects = session2.Effects.With(product.Effect, result.Value);
		}
		return result;
	}

	public async Task<ConsumeResult> RedeemEventTicketAsync(ClientSession session, byte cell, int itemId)
	{
		ClientSession session2 = session;
		int? amount = EventTicketRules.Amount(itemId);
		if (!amount.HasValue || !BoxCellHolds(session2, cell, itemId))
		{
			return default(ConsumeResult);
		}
		return await UnderCharacterLockAsync(session2, () => _db.RedeemEventTicketAsync(session2.GameInfoId, StorageCell(session2, cell, itemId), amount.Value));
	}

	public async Task<byte> UseExpBagAsync(ClientSession session, byte cell, int itemId)
	{
		ClientSession session2 = session;
		uint? amount = ExpBagRules.Amount(itemId);
		ItemDef itemDef = FindItemDef(itemId);
		if (!amount.HasValue || itemDef == null || session2.ActiveCharId <= 0 || !BoxCellHolds(session2, cell, itemId))
		{
			return 1;
		}
		if ((itemDef.Class & (1 << (int)session2.CharClass)) == 0)
		{
			return 1;
		}
		return await UnderCharacterLockAsync(session2, (Func<Task<byte>>)async delegate
		{
			CharacterProgressionState characterProgressionState = CurrentProgression(session2);
			CharacterProgressionState after = CharacterProgression.Project(characterProgressionState, amount.Value, (byte level) => LevelUpThreshold(session2.CharClass, level));
			if (!(await _db.UseExpBagAsync(session2.GameInfoId, session2.ActiveCharId, StorageCell(session2, cell, itemId), characterProgressionState, after)))
			{
				return 4;
			}
			session2.CharExp = after.Exp;
			session2.CharLevel = after.Level;
			session2.CharLevelPoint = after.LevelPoint;
			Log.Ok("level", "[{0}] bolsa {1}: +{2} EXP -> nivel {3}", session2.Slot, itemId, amount, after.Level);
			return 0;
		});
	}

	public async Task<CharSummary?> ActiveCharacterSummaryAsync(ClientSession session)
	{
		CharacterInfo characterInfo = await _db.LoadActiveCharacterAsync(session.GameInfoId);
		if (characterInfo == null || characterInfo.Id != session.ActiveCharId)
		{
			return null;
		}
		CharSummary charSummary = new CharSummary();
		charSummary.CharacterId = characterInfo.Id;
		charSummary.Name = characterInfo.Name;
		charSummary.Auth = characterInfo.Auth;
		charSummary.TotalRank = characterInfo.TotalRank;
		charSummary.ClassRank = characterInfo.ClassRank;
		charSummary.Class = characterInfo.Class;
		charSummary.Level = SanitizeCharLevel(characterInfo.Level);
		charSummary.Exp = SanitizeCharExp(characterInfo.Class, characterInfo.Level, characterInfo.Exp);
		charSummary.LevelPoint = characterInfo.LevelPoint;
		charSummary.Win = (uint)Math.Max(0, characterInfo.Win);
		charSummary.Lose = (uint)Math.Max(0, characterInfo.Lose);
		charSummary.Draw = (uint)Math.Max(0, characterInfo.Draw);
		charSummary.StatBuff = characterInfo.StatBuff;
		charSummary.StatBuffExpiry = characterInfo.StatBuffExpiry;
		charSummary.Stats = new ushort[10] { characterInfo.Hit1, characterInfo.Hit2, characterInfo.Hit3, characterInfo.Hit4, characterInfo.Chit, characterInfo.Hp, characterInfo.Ap, characterInfo.AttackSpeed, characterInfo.Speed, characterInfo.Maxcp };
		return charSummary;
	}

	private static StorageItem StorageCell(ClientSession session, byte cell, int itemId)
	{
		return new StorageItem(session.BoxRowId[cell], itemId, session.BoxLevel[cell], cell, 0, 0, Posted: false, 0, 0L);
	}

	public async Task<(StatBuffOutcome Outcome, StatBuffState State)> UseStatBuffAsync(ClientSession session, CharacterCellRequest request)
	{
		ClientSession session2 = session;
		int itemId = CellItem(session2, request.Cell);
		StatBuffProduct product = StatBuffRules.Product(itemId);
		if (product == null || session2.ActiveCharId <= 0 || request.CharacterId != (uint)session2.ActiveCharId)
		{
			return (Outcome: StatBuffOutcome.Failed, State: default(StatBuffState));
		}
		return await UnderCharacterLockAsync(session2, () => _db.UseStatBuffAsync(session2.GameInfoId, session2.ActiveCharId, StorageCell(session2, request.Cell, itemId), product));
	}

	public async Task<(ConsumeResult Result, int Points)> UsePuStatAsync(ClientSession session, byte cell)
	{
		ClientSession session2 = session;
		int itemId = CellItem(session2, cell);
		int? points = PuStatRules.Points(itemId);
		if (!points.HasValue)
		{
			return (Result: default(ConsumeResult), Points: 0);
		}
		ConsumeResult item = await UnderCharacterLockAsync(session2, () => _db.UsePuStatAsync(session2.GameInfoId, StorageCell(session2, cell, itemId), points.Value));
		if (item.Success)
		{
			session2.PowerLevelPoint = item.Value;
		}
		return (Result: item, Points: points.Value);
	}

	public async Task<PostMarkOutcome> RemovePostMarkAsync(ClientSession session, PostMarkRemoveRequest request)
	{
		ClientSession session2 = session;
		int target = CellItem(session2, request.TargetCell);
		if (CellItem(session2, request.RemoverCell) != 10161 || target == 0 || request.RemoverCell == request.TargetCell)
		{
			return PostMarkOutcome.Failed;
		}
		return await UnderCharacterLockAsync(session2, () => _db.RemovePostMarkAsync(session2.GameInfoId, StorageCell(session2, request.RemoverCell, 10161), StorageCell(session2, request.TargetCell, target)));
	}

	private static int CellItem(ClientSession session, byte cell)
	{
		if (cell >= session.BoxItems.Count || session.BoxRowId[cell] <= 0)
		{
			return 0;
		}
		return session.BoxItems[cell];
	}

	private void DeliverZombieRound(Field field, long now)
	{
		if (field.Mode != 9)
		{
			return;
		}
		foreach (ZombieRespawn item in field.TakeDueZombieRespawns(now))
		{
			field.BroadcastFieldPlaying(284, ZombieFrames925.RespawnPayload(item));
			Log.Info("zombie", "field {0}: asiento {1} reaparece como zombi en ({2:F1}, {3:F1}, {4:F1})", field.Id, item.Seat, item.Position.X, item.Position.Y, item.Position.Z);
		}
		foreach (ZombieRoundOutcome item2 in field.TakeZombieRoundOutcomes())
		{
			_db.AddZombieRoundAsync(item2);
		}
	}
}
