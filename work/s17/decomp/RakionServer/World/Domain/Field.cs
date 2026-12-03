using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Runtime.CompilerServices;
using RakionServer.Common;
using RakionServer.World.Network;

namespace RakionServer.World.Domain;

public sealed class Field
{
	[CompilerGenerated]
	private sealed class _003CClosedSeats_003Ed__133 : IEnumerable<byte>, IEnumerable, IEnumerator<byte>, IEnumerator, IDisposable
	{
		private int _003C_003E1__state;

		private byte _003C_003E2__current;

		private int _003C_003El__initialThreadId;

		public Field _003C_003E4__this;

		private int _003Cseat_003E5__2;

		byte IEnumerator<byte>.Current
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
		public _003CClosedSeats_003Ed__133(int _003C_003E1__state)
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
			Field field = _003C_003E4__this;
			if (num != 0)
			{
				if (num != 1)
				{
					return false;
				}
				_003C_003E1__state = -1;
				goto IL_0081;
			}
			_003C_003E1__state = -1;
			_003Cseat_003E5__2 = 0;
			goto IL_0091;
			IL_0081:
			_003Cseat_003E5__2++;
			goto IL_0091;
			IL_0091:
			if (_003Cseat_003E5__2 < field.Slots.Length)
			{
				if (field.Slots[_003Cseat_003E5__2].State == 5 && field.Slots[_003Cseat_003E5__2].Session == null && field.Slots[_003Cseat_003E5__2].Bot == null)
				{
					_003C_003E2__current = (byte)_003Cseat_003E5__2;
					_003C_003E1__state = 1;
					return true;
				}
				goto IL_0081;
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
		IEnumerator<byte> IEnumerable<byte>.GetEnumerator()
		{
			_003CClosedSeats_003Ed__133 result;
			if (_003C_003E1__state == -2 && _003C_003El__initialThreadId == Environment.CurrentManagedThreadId)
			{
				_003C_003E1__state = 0;
				result = this;
			}
			else
			{
				result = new _003CClosedSeats_003Ed__133(0)
				{
					_003C_003E4__this = _003C_003E4__this
				};
			}
			return result;
		}

		[DebuggerHidden]
		IEnumerator IEnumerable.GetEnumerator()
		{
			return ((IEnumerable<byte>)this).GetEnumerator();
		}
	}

	[CompilerGenerated]
	private sealed class _003CSeatSearchOrder_003Ed__131 : IEnumerable<int>, IEnumerable, IEnumerator<int>, IEnumerator, IDisposable
	{
		private int _003C_003E1__state;

		private int _003C_003E2__current;

		private int _003C_003El__initialThreadId;

		public Field _003C_003E4__this;

		private int _003Chalf_003E5__2;

		private int _003Cfirst_003E5__3;

		private int _003Csecond_003E5__4;

		private int _003Ci_003E5__5;

		int IEnumerator<int>.Current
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
		public _003CSeatSearchOrder_003Ed__131(int _003C_003E1__state)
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
			Field field = _003C_003E4__this;
			switch (num)
			{
			default:
				return false;
			case 0:
			{
				_003C_003E1__state = -1;
				_003Chalf_003E5__2 = field.Slots.Length / 2;
				if (field.Mode == 0)
				{
					_003Ci_003E5__5 = 0;
					goto IL_007c;
				}
				int num2 = 0;
				int num3 = 0;
				for (int i = 0; i < field.Slots.Length; i++)
				{
					if (field.Slots[i].Session != null || field.Slots[i].Bot != null)
					{
						if (i < _003Chalf_003E5__2)
						{
							num2++;
						}
						else
						{
							num3++;
						}
					}
				}
				_003Cfirst_003E5__3 = ((num3 < num2) ? _003Chalf_003E5__2 : ((num2 >= num3) ? ((num2 != 0) ? _003Chalf_003E5__2 : 0) : 0));
				_003Csecond_003E5__4 = ((_003Cfirst_003E5__3 == 0) ? _003Chalf_003E5__2 : 0);
				_003Ci_003E5__5 = 0;
				goto IL_0157;
			}
			case 1:
				_003C_003E1__state = -1;
				_003Ci_003E5__5++;
				goto IL_007c;
			case 2:
				_003C_003E1__state = -1;
				_003Ci_003E5__5++;
				goto IL_0157;
			case 3:
				{
					_003C_003E1__state = -1;
					_003Ci_003E5__5++;
					break;
				}
				IL_007c:
				if (_003Ci_003E5__5 < field.Slots.Length)
				{
					_003C_003E2__current = _003Ci_003E5__5;
					_003C_003E1__state = 1;
					return true;
				}
				return false;
				IL_0157:
				if (_003Ci_003E5__5 < _003Chalf_003E5__2)
				{
					_003C_003E2__current = _003Cfirst_003E5__3 + _003Ci_003E5__5;
					_003C_003E1__state = 2;
					return true;
				}
				_003Ci_003E5__5 = 0;
				break;
			}
			if (_003Ci_003E5__5 < _003Chalf_003E5__2)
			{
				_003C_003E2__current = _003Csecond_003E5__4 + _003Ci_003E5__5;
				_003C_003E1__state = 3;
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
		IEnumerator<int> IEnumerable<int>.GetEnumerator()
		{
			_003CSeatSearchOrder_003Ed__131 result;
			if (_003C_003E1__state == -2 && _003C_003El__initialThreadId == Environment.CurrentManagedThreadId)
			{
				_003C_003E1__state = 0;
				result = this;
			}
			else
			{
				result = new _003CSeatSearchOrder_003Ed__131(0)
				{
					_003C_003E4__this = _003C_003E4__this
				};
			}
			return result;
		}

		[DebuggerHidden]
		IEnumerator IEnumerable.GetEnumerator()
		{
			return ((IEnumerable<int>)this).GetEnumerator();
		}
	}

	[CompilerGenerated]
	private sealed class _003Cget_BotSlots_003Ed__1 : IEnumerable<PlayerRec>, IEnumerable, IEnumerator<PlayerRec>, IEnumerator, IDisposable
	{
		private int _003C_003E1__state;

		private PlayerRec _003C_003E2__current;

		private int _003C_003El__initialThreadId;

		public Field _003C_003E4__this;

		private PlayerRec[] _003C_003E7__wrap1;

		private int _003C_003E7__wrap2;

		PlayerRec IEnumerator<PlayerRec>.Current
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
		public _003Cget_BotSlots_003Ed__1(int _003C_003E1__state)
		{
			this._003C_003E1__state = _003C_003E1__state;
			_003C_003El__initialThreadId = Environment.CurrentManagedThreadId;
		}

		[DebuggerHidden]
		void IDisposable.Dispose()
		{
			_003C_003E7__wrap1 = null;
			_003C_003E1__state = -2;
		}

		private bool MoveNext()
		{
			int num = _003C_003E1__state;
			Field field = _003C_003E4__this;
			if (num != 0)
			{
				if (num != 1)
				{
					return false;
				}
				_003C_003E1__state = -1;
				goto IL_0060;
			}
			_003C_003E1__state = -1;
			_003C_003E7__wrap1 = field.Slots;
			_003C_003E7__wrap2 = 0;
			goto IL_006e;
			IL_0060:
			_003C_003E7__wrap2++;
			goto IL_006e;
			IL_006e:
			if (_003C_003E7__wrap2 < _003C_003E7__wrap1.Length)
			{
				PlayerRec playerRec = _003C_003E7__wrap1[_003C_003E7__wrap2];
				if (playerRec.IsBot)
				{
					_003C_003E2__current = playerRec;
					_003C_003E1__state = 1;
					return true;
				}
				goto IL_0060;
			}
			_003C_003E7__wrap1 = null;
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
		IEnumerator<PlayerRec> IEnumerable<PlayerRec>.GetEnumerator()
		{
			_003Cget_BotSlots_003Ed__1 result;
			if (_003C_003E1__state == -2 && _003C_003El__initialThreadId == Environment.CurrentManagedThreadId)
			{
				_003C_003E1__state = 0;
				result = this;
			}
			else
			{
				result = new _003Cget_BotSlots_003Ed__1(0)
				{
					_003C_003E4__this = _003C_003E4__this
				};
			}
			return result;
		}

		[DebuggerHidden]
		IEnumerator IEnumerable.GetEnumerator()
		{
			return ((IEnumerable<PlayerRec>)this).GetEnumerator();
		}
	}

	private ChristmasCreatureState _christmasState;

	private IReadOnlyList<ChristmasGift> _christmasGifts = Array.Empty<ChristmasGift>();

	private ChristmasSpawn? _christmasSpawn;

	private uint _christmasAnnounced;

	public const byte StageDeathCause925 = 7;

	public const int StageDeathGraceMs925 = 2500;

	public const byte StageFailReason925 = 3;

	public const byte NoSeat = 20;

	public const int RoundFreezeDurationMs = 3000;

	private const ushort DefaultRoundDurationSec = 432;

	public int Id;

	public string Name;

	public string CreatorCharacterName;

	public string Password;

	public string Description;

	public bool Searchable;

	public byte Mode;

	public byte MaxPlayers;

	public ClientSession? Master;

	public int MasterSlot;

	public byte State;

	public int SlotEnabled;

	public byte MapId;

	public byte MinLevel;

	public byte[]? CreateRecord925;

	public byte MaxLevel;

	public byte LevelRangeCode;

	public byte LeaderSlotA;

	public byte LeaderSlotB;

	public byte StateB;

	public byte StateMode;

	public byte FieldFlag119;

	public MatchPhase Phase;

	public long DeadlineMs;

	public byte Round;

	public byte MaxRounds;

	public ushort RoundDurationSec;

	public byte FragLimit;

	public byte Warned30;

	public byte RoundEndReason;

	public byte LosingSideWire;

	public byte Wins0;

	public byte Wins1;

	public byte Score0;

	public byte Score1;

	public short ObjectivePairA;

	public short ObjectivePairB;

	public ushort BossTargetA;

	public ushort BossTargetB;

	public bool ObjectiveDecided;

	public bool HasTunnelingClient;

	public bool Settled;

	public readonly object SyncRoot;

	public readonly PlayerRec[] Slots;

	public readonly List<ClientSession> Players;

	public bool LadderResultsSent;

	public const long DuplicateWindowMs = 1500L;

	private const int MaxLetterDrops = 32;

	private readonly List<LetterDrop> _letterDrops;

	private uint _nextLetterDropId;

	private uint _lastClaimedDropId;

	private long _lastClaimMs;

	public const int ZombieRespawnDelayMs = 3000;

	public Func<int, int> ZombieHostPicker;

	private readonly List<ZombieRespawn> _zombieRespawns;

	private readonly List<ZombieRoundOutcome> _zombieOutcomes;

	private static readonly int[] TeamASeats = new int[10] { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 };

	private static readonly int[] TeamBSeats = new int[10] { 10, 11, 12, 13, 14, 15, 16, 17, 18, 19 };

	private const int VotePenaltyCapacity = 10;

	private const long VoteDurationMs = 60000L;

	private const long VotePenaltyDurationMs = 1800000L;

	private readonly string?[] _votePenaltyIdentity;

	private readonly long[] _votePenaltyDeadlineMs;

	private bool _voteActive;

	private byte _votePenaltySlot;

	private byte _voteTargetSeat;

	private string _voteReason;

	private long _voteDeadlineMs;

	private const byte ClanWarRecordType925 = 3;

	public IEnumerable<PlayerRec> BotSlots
	{
		[IteratorStateMachine(typeof(_003Cget_BotSlots_003Ed__1))]
		get
		{
			//yield-return decompiler failed: Unexpected instruction in Iterator.Dispose()
			return new _003Cget_BotSlots_003Ed__1(-2)
			{
				_003C_003E4__this = this
			};
		}
	}

	public int BotCount
	{
		get
		{
			int num = 0;
			PlayerRec[] slots = Slots;
			for (int i = 0; i < slots.Length; i++)
			{
				if (slots[i].IsBot)
				{
					num++;
				}
			}
			return num;
		}
	}

	public bool HasHumans
	{
		get
		{
			PlayerRec[] slots = Slots;
			foreach (PlayerRec playerRec in slots)
			{
				if (playerRec.Session != null && playerRec.Occupied)
				{
					return true;
				}
			}
			return false;
		}
	}

	public ChristmasCreatureState ChristmasState
	{
		get
		{
			lock (SyncRoot)
			{
				return _christmasState;
			}
		}
	}

	public IReadOnlyList<ChristmasGift> ChristmasGifts
	{
		get
		{
			lock (SyncRoot)
			{
				return _christmasGifts;
			}
		}
	}

	public bool IsClanWar => IsClanWar925();

	public long CombatStartsAtMs { get; private set; }

	public byte Mvp0 => LeaderSlotA;

	public byte Mvp1 => LeaderSlotB;

	public Guid MatchId { get; private set; }

	public int Count
	{
		get
		{
			lock (Players)
			{
				int num = 0;
				foreach (ClientSession player in Players)
				{
					PlayerRec? playerRec = FindRec(player);
					if (playerRec == null || !playerRec.Observer)
					{
						num++;
					}
				}
				return num;
			}
		}
	}

	public bool IsLadder { get; private set; }

	public LadderTeams<ClientSession>? LadderTeams { get; private set; }

	public byte LadderMode { get; private set; }

	public byte HostZombieSeat { get; private set; }

	private bool IsZombieMode
	{
		get
		{
			if (Mode == 9)
			{
				return !IsLadder;
			}
			return false;
		}
	}

	public bool VoteActive => _voteActive;

	public byte VotePenaltySlot => _votePenaltySlot;

	public byte VoteTargetSeat => _voteTargetSeat;

	public string VoteReason => _voteReason;

	public int AddBot(BotPlayer bot, byte team)
	{
		int num = ((team != 0) ? 10 : 0);
		int num2 = num + 10;
		for (int i = num; i < num2 && i < Slots.Length; i++)
		{
			PlayerRec playerRec = Slots[i];
			if (playerRec.State == 0 && playerRec.Session == null && playerRec.Bot == null)
			{
				bot.Seat = (byte)i;
				playerRec.Bot = bot;
				playerRec.State = 2;
				playerRec.WeaponState = 1;
				playerRec.Dead = false;
				return i;
			}
		}
		return -1;
	}

	public void MarkBotsLoaded()
	{
		foreach (PlayerRec botSlot in BotSlots)
		{
			if (botSlot.State == 3)
			{
				botSlot.State = 4;
			}
		}
	}

	public bool RemoveBot(byte seat)
	{
		PlayerRec playerRec = RecAt(seat);
		if (playerRec == null || playerRec.Bot == null)
		{
			return false;
		}
		ClearBotSlot(playerRec);
		return true;
	}

	public int RemoveAllBots()
	{
		int num = 0;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Bot != null)
			{
				ClearBotSlot(playerRec);
				num++;
			}
		}
		return num;
	}

	private static void ClearBotSlot(PlayerRec rec)
	{
		rec.Bot = null;
		rec.State = 0;
		rec.WeaponState = 1;
		rec.Dead = false;
		rec.RoundScore = 0;
		rec.CounterA = 0;
		rec.CounterB = 0;
		rec.ResultPoints = 0u;
		rec.VoteState = 0;
		rec.Position = default(BotVector);
		rec.Heading = 0f;
		rec.Combat.Reset();
		rec.Vitals.Reset();
	}

	public void SetChristmasCreature(ChristmasSpawn? spawn, IReadOnlyList<ChristmasGift>? gifts = null)
	{
		lock (SyncRoot)
		{
			_christmasState = (spawn.HasValue ? ChristmasCreatureState.Alive : ChristmasCreatureState.None);
			object christmasGifts;
			if (spawn.HasValue)
			{
				christmasGifts = gifts ?? Array.Empty<ChristmasGift>();
			}
			else
			{
				IReadOnlyList<ChristmasGift> readOnlyList = Array.Empty<ChristmasGift>();
				christmasGifts = readOnlyList;
			}
			_christmasGifts = (IReadOnlyList<ChristmasGift>)christmasGifts;
			_christmasSpawn = spawn;
			_christmasAnnounced = 0u;
		}
	}

	public void MarkChristmasAnnounced()
	{
		lock (SyncRoot)
		{
			if (!_christmasSpawn.HasValue)
			{
				return;
			}
			for (int i = 0; i < Slots.Length; i++)
			{
				if (Slots[i].Occupied && Slots[i].Session != null)
				{
					_christmasAnnounced |= (uint)(1 << i);
				}
			}
		}
	}

	public ChristmasResend ChristmasResendFor(byte seat, bool master, out ChristmasSpawn spawn)
	{
		lock (SyncRoot)
		{
			spawn = _christmasSpawn.GetValueOrDefault();
			if (!_christmasSpawn.HasValue || seat >= Slots.Length)
			{
				return ChristmasResend.Plain;
			}
			uint num = (uint)(1 << (int)seat);
			if (master && (_christmasAnnounced & num) != 0)
			{
				return ChristmasResend.Skip;
			}
			_christmasAnnounced |= num;
			return ChristmasResend.WithCreature;
		}
	}

	public ChristmasBoxDrop? KillChristmasCreature(byte seat, float x, float y, float z)
	{
		lock (SyncRoot)
		{
			if (_christmasState != ChristmasCreatureState.Alive)
			{
				return null;
			}
			_christmasState = ChristmasCreatureState.Dead;
			return new ChristmasBoxDrop(seat, x, y, z);
		}
	}

	public bool ClaimChristmasBox()
	{
		lock (SyncRoot)
		{
			if (_christmasState != ChristmasCreatureState.Dead)
			{
				return false;
			}
			_christmasState = ChristmasCreatureState.BoxClaimed;
			return true;
		}
	}

	public int TeamClan(int team)
	{
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Team == team && !playerRec.Observer)
			{
				ClientSession session = playerRec.Session;
				if (session != null && session.ClanId > 0)
				{
					return session.ClanId;
				}
			}
		}
		return 0;
	}

	public int TeamCount(int team)
	{
		int num = 0;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Team == team && playerRec.Participant && playerRec.Session != null)
			{
				num++;
			}
		}
		return num;
	}

	public RoomJoinStatus ClanWarJoinStatus(ClientSession session)
	{
		return ClanWarRules.JoinStatus(session.ClanId, TeamClan(0), TeamClan(1));
	}

	private byte? ClanWarSeatTeam(ClientSession session)
	{
		if (!IsClanWar)
		{
			return null;
		}
		return ClanWarRules.TeamFor(session.ClanId, TeamClan(0), TeamClan(1));
	}

	public DeathReportResult ApplyReportedDeath(int victimSeat, int killerSeat, byte cause)
	{
		return ApplyReportedDeath(victimSeat, killerSeat, cause, null, Environment.TickCount64);
	}

	public DeathReportResult ApplyReportedDeath(int victimSeat, int killerSeat, byte cause, BotVector? deathPosition, long now)
	{
		PlayerRec playerRec = RecAt(victimSeat);
		if (playerRec == null || !playerRec.Playing || playerRec.Dead)
		{
			return default(DeathReportResult);
		}
		playerRec.Cause = cause;
		DeathReportResult deathReportResult;
		if (IsLadder)
		{
			deathReportResult = ApplyLadderDeath(playerRec);
		}
		else
		{
			DeathReportResult deathReportResult2;
			switch (Mode)
			{
			case 0:
			case 1:
				deathReportResult2 = ApplyEliminationDeath(playerRec, killerSeat);
				break;
			case 2:
				deathReportResult2 = ApplyDeathmatchDeath(playerRec, killerSeat, cause);
				break;
			case 3:
				deathReportResult2 = ApplyTeamDeath(playerRec, killerSeat, cause);
				break;
			case 4:
				deathReportResult2 = ApplyBossDeath(playerRec, killerSeat);
				break;
			case 9:
				deathReportResult2 = ApplyZombieDeath(playerRec, killerSeat, deathPosition, now);
				break;
			default:
				deathReportResult2 = default(DeathReportResult);
				break;
			}
			deathReportResult = deathReportResult2;
		}
		DeathReportResult result = deathReportResult;
		if (result.Processed)
		{
			playerRec.Session?.ResetFieldPotionUsage();
		}
		return result;
	}

	public bool ApplyPlayerDeparture(byte seat)
	{
		PlayerRec playerRec = RecAt(seat);
		if (playerRec == null || playerRec.State == 0)
		{
			return false;
		}
		if (playerRec.Observer)
		{
			playerRec.State = 0;
			return false;
		}
		byte state = playerRec.State;
		bool flag = (uint)(state - 3) <= 1u;
		bool wasLeader = seat == LeaderSlotA || seat == LeaderSlotB;
		playerRec.State = 0;
		if (!flag || State != 2 || Phase != MatchPhase.Playing)
		{
			return false;
		}
		return EndRoundAfterDeparture(seat, wasLeader);
	}

	private bool EndRoundAfterDeparture(byte seat, bool wasLeader)
	{
		if (State != 2 || Phase != MatchPhase.Playing)
		{
			return false;
		}
		MatchPhase phase = Phase;
		switch (Mode)
		{
		case 0:
			EndStageRoundIfNeeded();
			break;
		case 1:
			EndEliminationRoundIfNeeded();
			break;
		case 2:
			if (CountActivePlayers() < 2)
			{
				BeginIndividualRoundEnd();
			}
			break;
		case 3:
			EndTeamRoundAfterDeparture();
			break;
		case 4:
			if (wasLeader)
			{
				CompleteTeamRound((seat < 10) ? ((byte)1) : ((byte)0), 1);
			}
			break;
		case 9:
			EndZombieRoundIfNeeded(Environment.TickCount64);
			break;
		}
		if (phase != Phase)
		{
			return Phase == MatchPhase.RoundEnd;
		}
		return false;
	}

	private DeathReportResult ApplyLadderDeath(PlayerRec victim)
	{
		victim.Dead = true;
		if (victim.Team == 0)
		{
			Score1 = AddByte(Score1, 1);
		}
		else
		{
			Score0 = AddByte(Score0, 1);
		}
		EndEliminationRoundIfNeeded();
		return new DeathReportResult(Processed: true, Score0, Score1);
	}

	private DeathReportResult ApplyEliminationDeath(PlayerRec victim, int killerSeat)
	{
		victim.Dead = true;
		if (Mode == 0)
		{
			EndStageRoundIfNeeded();
		}
		else
		{
			EndEliminationRoundIfNeeded();
		}
		byte b = (byte)killerSeat;
		return new DeathReportResult(Processed: true, b, b);
	}

	public bool ApplyStageClear(int senderSeat)
	{
		if (Mode != 0 || State != 2 || Phase != MatchPhase.Playing || senderSeat != MasterSlot)
		{
			return false;
		}
		CompleteTeamRound(0, 2);
		return Phase == MatchPhase.RoundEnd;
	}

	private DeathReportResult ApplyDeathmatchDeath(PlayerRec victim, int killerSeat, byte cause)
	{
		PlayerRec playerRec = RecAt(killerSeat);
		if (playerRec == null || !playerRec.Playing)
		{
			return default(DeathReportResult);
		}
		if (cause == 1)
		{
			if (victim.RoundScore > 0)
			{
				victim.RoundScore--;
			}
		}
		else
		{
			playerRec.RoundScore = AddByte(playerRec.RoundScore, 1);
		}
		if (FragLimit > 0 && playerRec.RoundScore >= FragLimit)
		{
			BeginIndividualRoundEnd();
		}
		return new DeathReportResult(Processed: true, victim.RoundScore, playerRec.RoundScore);
	}

	private DeathReportResult ApplyTeamDeath(PlayerRec victim, int killerSeat, byte cause)
	{
		int num;
		int delta;
		if ((cause == 1 || cause == 8) ? true : false)
		{
			num = ((victim.Team == 0) ? 1 : 0);
			delta = 1;
		}
		else
		{
			num = ((killerSeat >= 10) ? 1 : 0);
			delta = 1;
		}
		if (num == 0)
		{
			Score0 = AddByte(Score0, delta);
		}
		else
		{
			Score1 = AddByte(Score1, delta);
		}
		byte b = ((num == 0) ? Score0 : Score1);
		if (FragLimit > 0 && b >= FragLimit)
		{
			CompleteTeamRound((byte)num, 1);
		}
		return new DeathReportResult(Processed: true, Score0, Score1);
	}

	private DeathReportResult ApplyBossDeath(PlayerRec victim, int killerSeat)
	{
		byte scoreB = RecAt(killerSeat)?.RoundScore ?? 0;
		if (victim.Slot == LeaderSlotA || victim.Slot == LeaderSlotB)
		{
			CompleteTeamRound((victim.Team == 0) ? ((byte)1) : ((byte)0), 1);
		}
		return new DeathReportResult(Processed: true, victim.RoundScore, scoreB);
	}

	private void EndEliminationRoundIfNeeded()
	{
		bool num = CountAlive(0) > 0;
		bool flag = CountAlive(1) > 0;
		if (!num)
		{
			CompleteTeamRound(1, 1);
		}
		else if (!flag)
		{
			CompleteTeamRound(0, 1);
		}
	}

	public bool FailStageAfterDeath925(int seat, long now)
	{
		PlayerRec playerRec = RecAt(seat);
		if (Mode != 0 || playerRec == null || !playerRec.Playing)
		{
			return false;
		}
		playerRec.Dead = true;
		if (State != 2 || Phase != MatchPhase.Playing || CountAlive(0) > 0)
		{
			return false;
		}
		Wins1 = AddByte(Wins1, 1);
		LosingSideWire = 0;
		RoundEndReason = 3;
		BeginRoundEndTimer(now);
		return true;
	}

	private void EndStageRoundIfNeeded()
	{
		if (CountAlive(0) == 0)
		{
			CompleteTeamRound(1, 1);
		}
	}

	private int CountActivePlayers()
	{
		int num = 0;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			byte state = playerRec.State;
			bool flag = (uint)(state - 3) <= 1u;
			if (flag && !playerRec.Observer)
			{
				num++;
			}
		}
		return num;
	}

	private void EndTeamRoundAfterDeparture()
	{
		int num = 0;
		int num2 = 0;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			byte state = playerRec.State;
			bool flag = (uint)(state - 3) <= 1u;
			if (flag && !playerRec.Observer)
			{
				if (playerRec.Team == 0)
				{
					num++;
				}
				else
				{
					num2++;
				}
			}
		}
		if (num == 0 && num2 > 0)
		{
			CompleteTeamRound(1, 1);
		}
		else if (num2 == 0 && num > 0)
		{
			CompleteTeamRound(0, 1);
		}
	}

	private void BeginIndividualRoundEnd()
	{
		RoundEndReason = 1;
		SetDeathmatchRoundResult();
		BeginRoundEndTimer();
	}

	private void CompleteTeamRound(byte winningTeam, byte reason = 1)
	{
		if (ObjectiveDecided || Phase != MatchPhase.Playing)
		{
			return;
		}
		ObjectiveDecided = true;
		RoundEndReason = reason;
		LosingSideWire = ((winningTeam == 0) ? ((byte)1) : ((byte)0));
		if (winningTeam == 0)
		{
			Wins0++;
		}
		else
		{
			Wins1++;
		}
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Playing && playerRec.Team == winningTeam)
			{
				if (winningTeam == 0)
				{
					playerRec.CounterA = AddByte(playerRec.CounterA, 1);
				}
				else
				{
					playerRec.CounterB = AddByte(playerRec.CounterB, 1);
				}
			}
		}
		BeginRoundEndTimer();
	}

	private void BeginRoundEndTimer()
	{
		BeginRoundEndTimer(Environment.TickCount64);
	}

	private void BeginRoundEndTimer(long now)
	{
		Phase = MatchPhase.RoundEnd;
		CombatStartsAtMs = 0L;
		DeadlineMs = now + (IsLadder ? 5000 : 15000);
	}

	private static byte AddByte(byte value, int delta)
	{
		return (byte)(value + delta);
	}

	public Field(int id)
	{
		Id = id;
		Name = "";
		CreatorCharacterName = "";
		Password = "";
		Description = "";
		Searchable = true;
		MaxPlayers = 8;
		MasterSlot = -1;
		LeaderSlotA = 20;
		LeaderSlotB = 20;
		MaxRounds = 1;
		RoundDurationSec = 432;
		SyncRoot = new object();
		Slots = NewSlots();
		Players = new List<ClientSession>();
		_letterDrops = new List<LetterDrop>();
		_lastClaimMs = long.MinValue;
		HostZombieSeat = 20;
		ZombieHostPicker = Random.Shared.Next;
		_zombieRespawns = new List<ZombieRespawn>();
		_zombieOutcomes = new List<ZombieRoundOutcome>();
		_votePenaltyIdentity = new string[10];
		_votePenaltyDeadlineMs = new long[10];
		_votePenaltySlot = 10;
		_voteReason = string.Empty;
		base._002Ector();
	}

	private static PlayerRec[] NewSlots()
	{
		PlayerRec[] array = new PlayerRec[20];
		for (int i = 0; i < array.Length; i++)
		{
			array[i] = new PlayerRec
			{
				Slot = i
			};
		}
		return array;
	}

	public bool CanAcceptGamePoint()
	{
		if (Mode != 0 && State == 2)
		{
			return Phase == MatchPhase.RoundEnd;
		}
		return false;
	}

	public bool IsCombatActive(long nowMs)
	{
		if (State == 2 && Phase == MatchPhase.Playing)
		{
			return nowMs >= CombatStartsAtMs;
		}
		return false;
	}

	public byte GamePointOutcome(byte seat, ushort resultMarker)
	{
		if (resultMarker == 0)
		{
			return 3;
		}
		if (Mode == 9)
		{
			return ZombieGamePointOutcome(seat);
		}
		if (Mode != 1 && Mode != 3 && Mode != 4)
		{
			return 3;
		}
		return LosingSideWire switch
		{
			0 => (byte)((seat >= 10) ? 1 : 2), 
			1 => (byte)((seat < 10) ? 1 : 2), 
			_ => 3, 
		};
	}

	public byte ResolveGamePointOutcome(byte seat, byte clientResult)
	{
		byte mode = Mode;
		if ((mode == 1 || (uint)(mode - 3) <= 1u || mode == 9) ? true : false)
		{
			return GamePointOutcome(seat, 1);
		}
		bool flag = (uint)(clientResult - 1) <= 2u;
		return (byte)(flag ? clientResult : 3);
	}

	public static LifetimeMatchRecord ProjectOutcome(byte outcome, LifetimeMatchRecord current)
	{
		return outcome switch
		{
			1 => current with
			{
				Win = current.Win + 1
			}, 
			2 => current with
			{
				Lose = current.Lose + 1
			}, 
			_ => current with
			{
				Draw = current.Draw + 1
			}, 
		};
	}

	public void Add(ClientSession s)
	{
		lock (Players)
		{
			if (!Players.Contains(s))
			{
				Players.Add(s);
			}
		}
	}

	public void Remove(ClientSession s)
	{
		lock (Players)
		{
			Players.Remove(s);
		}
		PlayerRec playerRec = FindRec(s);
		if (playerRec != null)
		{
			playerRec.Session = null;
			playerRec.State = (byte)((playerRec.Observer && playerRec.ObserverSeatWasClosed) ? 5 : 0);
			playerRec.Observer = false;
			playerRec.ObserverSeatWasClosed = false;
			playerRec.WeaponState = 1;
			playerRec.Dead = false;
			playerRec.RoundScore = 0;
			playerRec.CounterA = 0;
			playerRec.CounterB = 0;
			playerRec.ResultPoints = 0u;
			playerRec.VoteState = 0;
			playerRec.UsesTunneling = false;
			playerRec.Position = default(BotVector);
			playerRec.Heading = 0f;
			playerRec.Combat.Reset();
			playerRec.Vitals.Reset();
			playerRec.InitialMovement = null;
		}
	}

	public TunnelingPresenceChange RegisterTunnelingPresence(byte seat, bool usesTunneling)
	{
		PlayerRec playerRec = RecAt(seat);
		if (playerRec == null)
		{
			return TunnelingPresenceChange.None;
		}
		playerRec.UsesTunneling = usesTunneling;
		if (!playerRec.UsesTunneling)
		{
			return TunnelingPresenceChange.None;
		}
		if (HasTunnelingClient)
		{
			return TunnelingPresenceChange.SyncEnabled;
		}
		HasTunnelingClient = true;
		return TunnelingPresenceChange.Enabled;
	}

	public TunnelingPresenceChange UnregisterTunnelingPresence(byte seat)
	{
		PlayerRec playerRec = RecAt(seat);
		if (playerRec == null || !playerRec.UsesTunneling)
		{
			return TunnelingPresenceChange.None;
		}
		playerRec.UsesTunneling = false;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec2 in slots)
		{
			byte state = playerRec2.State;
			bool flag = (uint)(state - 3) <= 1u;
			if (flag && playerRec2.UsesTunneling)
			{
				return TunnelingPresenceChange.None;
			}
		}
		if (!HasTunnelingClient)
		{
			return TunnelingPresenceChange.None;
		}
		HasTunnelingClient = false;
		return TunnelingPresenceChange.Disabled;
	}

	public PlayerRec? FindRec(ClientSession s)
	{
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Session == s)
			{
				return playerRec;
			}
		}
		return null;
	}

	public PlayerRec? RecAt(int seat)
	{
		if (seat < 0 || seat >= Slots.Length)
		{
			return null;
		}
		return Slots[seat];
	}

	public bool TryResolveSlotUdpRelay(ClientSession sender, byte targetSeat, out ClientSession? target, out byte senderSeat)
	{
		target = null;
		senderSeat = 20;
		PlayerRec playerRec = FindRec(sender);
		PlayerRec playerRec2 = RecAt(targetSeat);
		if (playerRec == null || playerRec2?.Session == null || !playerRec2.Occupied)
		{
			return false;
		}
		target = playerRec2.Session;
		senderSeat = (byte)playerRec.Slot;
		return true;
	}

	public int AssignSeat(ClientSession s)
	{
		PlayerRec playerRec = FindRec(s);
		if (playerRec != null)
		{
			return playerRec.Slot;
		}
		int num = Slots.Length / 2;
		byte? b = ClanWarSeatTeam(s) ?? LadderSeatTeam(s);
		if ((IsClanWar || IsLadder) && !b.HasValue)
		{
			return -1;
		}
		foreach (int item in SeatSearchOrder())
		{
			if (b.HasValue)
			{
				byte valueOrDefault = b.GetValueOrDefault();
				if (((item >= num) ? 1u : 0u) != valueOrDefault)
				{
					continue;
				}
			}
			if (Slots[item].State == 0 && Slots[item].Session == null)
			{
				Slots[item].Session = s;
				Slots[item].State = 1;
				Slots[item].WeaponState = 1;
				Slots[item].Dead = false;
				Slots[item].RoundScore = 0;
				Slots[item].CounterA = 0;
				Slots[item].CounterB = 0;
				Slots[item].ResultPoints = 0u;
				Slots[item].VoteState = 0;
				Slots[item].Position = default(BotVector);
				Slots[item].Heading = 0f;
				Slots[item].Combat.Reset();
				Slots[item].Vitals.Reset();
				return item;
			}
		}
		return -1;
	}

	public int AssignObserverSeat(ClientSession s)
	{
		PlayerRec playerRec = FindRec(s);
		if (playerRec != null)
		{
			if (!playerRec.Observer)
			{
				return -1;
			}
			return playerRec.Slot;
		}
		PlayerRec playerRec2 = null;
		byte[] array = new byte[2] { 5, 0 };
		foreach (byte b in array)
		{
			int num = Slots.Length - 1;
			while (num >= 0 && playerRec2 == null)
			{
				if (IsUsableTeamSeat((byte)num) && Slots[num].State == b && Slots[num].Session == null && Slots[num].Bot == null)
				{
					playerRec2 = Slots[num];
				}
				num--;
			}
		}
		if (playerRec2 == null)
		{
			return -1;
		}
		playerRec2.ObserverSeatWasClosed = playerRec2.State == 5;
		playerRec2.Observer = true;
		playerRec2.Session = s;
		playerRec2.State = 1;
		playerRec2.WeaponState = 1;
		playerRec2.Dead = false;
		playerRec2.RoundScore = 0;
		playerRec2.CounterA = 0;
		playerRec2.CounterB = 0;
		playerRec2.ResultPoints = 0u;
		playerRec2.VoteState = 0;
		playerRec2.Position = default(BotVector);
		playerRec2.Heading = 0f;
		playerRec2.Combat.Reset();
		playerRec2.Vitals.Reset();
		return playerRec2.Slot;
	}

	[IteratorStateMachine(typeof(_003CSeatSearchOrder_003Ed__131))]
	private IEnumerable<int> SeatSearchOrder()
	{
		//yield-return decompiler failed: Unexpected instruction in Iterator.Dispose()
		return new _003CSeatSearchOrder_003Ed__131(-2)
		{
			_003C_003E4__this = this
		};
	}

	public void InitializeLobbySlots()
	{
		if (Mode == 0)
		{
			CloseSeatRange(MaxPlayers, Slots.Length);
			return;
		}
		int start = (MaxPlayers + 1) / 2;
		int num = MaxPlayers / 2;
		CloseSeatRange(start, 10);
		CloseSeatRange(10 + num, Slots.Length);
	}

	[IteratorStateMachine(typeof(_003CClosedSeats_003Ed__133))]
	public IEnumerable<byte> ClosedSeats()
	{
		//yield-return decompiler failed: Unexpected instruction in Iterator.Dispose()
		return new _003CClosedSeats_003Ed__133(-2)
		{
			_003C_003E4__this = this
		};
	}

	private void CloseSeatRange(int start, int end)
	{
		for (int i = Math.Clamp(start, 0, Slots.Length); i < Math.Clamp(end, 0, Slots.Length); i++)
		{
			if (Slots[i].Session == null && Slots[i].Bot == null)
			{
				Slots[i].State = 5;
			}
		}
	}

	public int CountPlaying()
	{
		int num = 0;
		PlayerRec[] slots = Slots;
		for (int i = 0; i < slots.Length; i++)
		{
			if (slots[i].Playing)
			{
				num++;
			}
		}
		return num;
	}

	public int CountReady()
	{
		int num = 0;
		PlayerRec[] slots = Slots;
		for (int i = 0; i < slots.Length; i++)
		{
			if (slots[i].Ready)
			{
				num++;
			}
		}
		return num;
	}

	public int CountAlive(int team)
	{
		int num = 0;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Playing && !playerRec.Dead && playerRec.Team == team)
			{
				num++;
			}
		}
		return num;
	}

	public bool HasHumanInGameplay()
	{
		PlayerRec[] slots = Slots;
		for (int i = 0; i < slots.Length; i++)
		{
			if (slots[i].Session?.Status == 3)
			{
				return true;
			}
		}
		return false;
	}

	public void BroadcastLobby(byte[] payload, ClientSession? except = null)
	{
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			ClientSession session = playerRec.Session;
			if (session != null && playerRec.Occupied && session != except)
			{
				try
				{
					session.SendEncryptedFrame(payload);
				}
				catch
				{
				}
			}
		}
	}

	public void BroadcastField(ushort msgType, byte[] data, ClientSession? except = null)
	{
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			ClientSession session = playerRec.Session;
			if (session != null && playerRec.Occupied && session != except)
			{
				try
				{
					session.SendMessage(msgType, data);
				}
				catch
				{
				}
			}
		}
	}

	public void BroadcastFieldPlaying(ushort msgType, byte[] data, ClientSession? except = null)
	{
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			ClientSession session = playerRec.Session;
			if (session != null && playerRec.InMatch && session != except)
			{
				try
				{
					session.SendMessage(msgType, data);
				}
				catch
				{
				}
			}
		}
	}

	public void Broadcast(byte[] payload, ClientSession? except = null)
	{
		BroadcastLobby(payload, except);
	}

	public byte[] Build0x48()
	{
		return Build0x48(RemainingSec());
	}

	public byte[] Build0x48(ushort remainingSec)
	{
		return new byte[12]
		{
			72,
			0,
			(byte)((Round == 0) ? 1 : Round),
			(byte)(remainingSec & 0xFFu),
			(byte)(remainingSec >> 8),
			Wins0,
			Wins1,
			Mvp0,
			Mvp1,
			0,
			0,
			0
		};
	}

	public byte[] Build0x49()
	{
		return new byte[5] { 73, 0, Round, Mvp0, Mvp1 };
	}

	public byte[] Build0x4a()
	{
		return new byte[4] { RoundEndReason, LosingSideWire, Wins0, Wins1 };
	}

	public byte[] BuildMatchEnd(byte reason)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(68).WriteByte(reason).WriteBytes(new byte[9]);
		return packetWriter.ToArray();
	}

	public ushort RemainingSec()
	{
		long tickCount = Environment.TickCount64;
		long num = (DeadlineMs - tickCount) / 1000;
		if (num < 0)
		{
			num = 0L;
		}
		if (num > 65535)
		{
			num = 65535L;
		}
		return (ushort)num;
	}

	public PlayerReadyTransition OnPlayerReady(ClientSession s)
	{
		return OnPlayerReady(s, Environment.TickCount64);
	}

	public PlayerReadyTransition OnPlayerReady(ClientSession s, long now)
	{
		PlayerRec playerRec = FindRec(s);
		if (State != 2 || ((int?)playerRec?.State).GetValueOrDefault() != 3)
		{
			return PlayerReadyTransition.Ignored;
		}
		playerRec.State = 4;
		playerRec.Dead = false;
		if (playerRec.Observer)
		{
			return Phase switch
			{
				MatchPhase.Playing => PlayerReadyTransition.JoinedPlaying, 
				MatchPhase.RoundEnd => PlayerReadyTransition.JoinedRoundEnd, 
				_ => PlayerReadyTransition.Waiting, 
			};
		}
		InitializeHumanVitals(playerRec);
		if (Phase == MatchPhase.Pre)
		{
			if (CountReady() != 0)
			{
				return PlayerReadyTransition.Waiting;
			}
			StartRound(now);
			return PlayerReadyTransition.Started;
		}
		if (Phase == MatchPhase.Playing)
		{
			if (Mode == 9)
			{
				MarkZombieLateJoin(playerRec);
			}
			return PlayerReadyTransition.JoinedPlaying;
		}
		if (Phase != MatchPhase.RoundEnd)
		{
			return PlayerReadyTransition.Ignored;
		}
		byte losingSideWire = LosingSideWire;
		if ((uint)losingSideWire <= 1u)
		{
			if (playerRec.Slot < 10)
			{
				playerRec.CounterB = AddByte(playerRec.CounterB, 1);
			}
			else
			{
				playerRec.CounterA = AddByte(playerRec.CounterA, 1);
			}
		}
		return PlayerReadyTransition.JoinedRoundEnd;
	}

	public void RelayPlayerMovement(PlayerRec source, byte[] movement)
	{
		if (source.InitialMovement == null)
		{
			source.InitialMovement = (byte[])movement.Clone();
		}
		byte[] data = BuildPlayerMovement(source, movement);
		BroadcastFieldPlaying(75, data, source.Session);
	}

	public int ReplayInitialMovementsTo(ClientSession target)
	{
		int num = 0;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Playing && playerRec.Session != target && playerRec.InitialMovement != null)
			{
				target.SendMessage(75, BuildPlayerMovement(playerRec, playerRec.InitialMovement));
				num++;
			}
		}
		return num;
	}

	public int ReplayPlayerSpawnsTo(ClientSession target)
	{
		int num = 0;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Playing && playerRec.Session != target)
			{
				target.SendMessage(69, FieldLifecycleFrames.Spawn((byte)playerRec.Slot));
				num++;
			}
		}
		return num;
	}

	private static byte[] BuildPlayerMovement(PlayerRec source, byte[] movement)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteByte((byte)source.Slot).WriteWord((ushort)movement.Length).WriteBytes(movement);
		return packetWriter.ToArray();
	}

	public void StartRound()
	{
		StartRound(Environment.TickCount64);
	}

	public void StartRound(long now)
	{
		Phase = MatchPhase.Playing;
		State = 2;
		if (Round == 0)
		{
			Round = 1;
		}
		CombatStartsAtMs = now + 3000;
		DeadlineMs = now + (long)RoundDurationSec * 1000L + 3000;
		Warned30 = 0;
		Score0 = 0;
		Score1 = 0;
		ObjectivePairA = 1;
		ObjectivePairB = 1;
		BossTargetA = 1;
		BossTargetB = 1;
		ObjectiveDecided = false;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Occupied)
			{
				playerRec.Dead = false;
				playerRec.Combat.Reset();
				if (playerRec.Bot != null)
				{
					playerRec.Bot.BeginRound();
				}
				else
				{
					InitializeHumanVitals(playerRec);
				}
			}
		}
		SelectBossLeaders();
		SelectHostZombie();
		Log.Ok("field", "field {0} round {1} iniciado (dur={2}s mode={3})", Id, Round, RoundDurationSec, Mode);
	}

	public void ResetMatch()
	{
		MatchId = Guid.NewGuid();
		CombatStartsAtMs = 0L;
		Round = 0;
		Wins0 = 0;
		Wins1 = 0;
		Score0 = 0;
		Score1 = 0;
		LosingSideWire = 0;
		RoundEndReason = 0;
		Warned30 = 0;
		ObjectivePairA = 0;
		ObjectivePairB = 0;
		BossTargetA = 0;
		BossTargetB = 0;
		ObjectiveDecided = false;
		Settled = false;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Occupied)
			{
				playerRec.RoundScore = 0;
				playerRec.CounterA = 0;
				playerRec.CounterB = 0;
				playerRec.ResultPoints = 0u;
				playerRec.InitialMovement = null;
				playerRec.ZombieRoundsWon = 0;
				playerRec.ZombieRoundsLost = 0;
			}
		}
		ResetZombieRound();
	}

	public byte DecideRoundWinnerByScore()
	{
		if (Mode == 2)
		{
			uint num = 0u;
			int num2 = 0;
			byte result = 2;
			PlayerRec[] slots = Slots;
			foreach (PlayerRec playerRec in slots)
			{
				if (playerRec.Participant)
				{
					if (num2 == 0 || playerRec.RoundScore > num)
					{
						num = playerRec.RoundScore;
						result = playerRec.Team;
						num2 = 1;
					}
					else if (playerRec.RoundScore == num)
					{
						num2++;
					}
				}
			}
			if (num2 != 1 || num == 0)
			{
				return 2;
			}
			return result;
		}
		if (Score0 <= Score1)
		{
			if (Score1 <= Score0)
			{
				return 2;
			}
			return 1;
		}
		return 0;
	}

	public void SelectBossLeaders()
	{
		LeaderSlotA = 20;
		LeaderSlotB = 20;
		if (Mode != 4)
		{
			return;
		}
		byte b = 0;
		byte b2 = 0;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Playing && playerRec.Session != null)
			{
				byte charLevel = playerRec.Session.CharLevel;
				if (playerRec.Team == 0 && charLevel > b)
				{
					b = charLevel;
					LeaderSlotA = (byte)playerRec.Slot;
				}
				else if (playerRec.Team == 1 && charLevel > b2)
				{
					b2 = charLevel;
					LeaderSlotB = (byte)playerRec.Slot;
				}
			}
		}
	}

	public bool OnPlayerExit(int victimSeat, byte cause)
	{
		PlayerRec playerRec = RecAt(victimSeat);
		if (playerRec == null || !playerRec.Participant || playerRec.Dead)
		{
			return false;
		}
		byte state = playerRec.State;
		bool flag = (uint)(state - 3) <= 1u;
		bool wasLeader = victimSeat == LeaderSlotA || victimSeat == LeaderSlotB;
		playerRec.Dead = true;
		playerRec.Cause = cause;
		playerRec.State = 1;
		if (flag)
		{
			return EndRoundAfterDeparture((byte)victimSeat, wasLeader);
		}
		return false;
	}

	public void ArmMatch(long now)
	{
		ResetMatch();
		State = 2;
		Phase = MatchPhase.Pre;
		CombatStartsAtMs = 0L;
		DeadlineMs = now + 40000;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Occupied)
			{
				playerRec.State = 3;
				playerRec.Dead = false;
			}
		}
	}

	private void SetDeathmatchRoundResult()
	{
		byte b = DecideRoundWinnerByScore();
		LosingSideWire = (byte)((b < 2) ? ((byte)(1 - b)) : 2);
	}

	public void EndRound(byte winningTeam)
	{
		if (Mode == 2)
		{
			RoundEndReason = 1;
			LosingSideWire = (byte)((winningTeam < 2) ? ((byte)(1 - winningTeam)) : 2);
			BeginRoundEndTimer();
		}
		else if (winningTeam < 2)
		{
			CompleteTeamRound(winningTeam, 1);
		}
		else
		{
			RoundEndReason = 1;
			LosingSideWire = 2;
			BeginRoundEndTimer();
		}
	}

	public void EndMatch(byte reason)
	{
		State = 1;
		Phase = MatchPhase.Pre;
		CombatStartsAtMs = 0L;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Occupied)
			{
				playerRec.State = (byte)((playerRec.Bot == null) ? 1 : 2);
				if (playerRec.Session != null)
				{
					playerRec.Session.Status = 2;
				}
				playerRec.Dead = false;
				playerRec.Position = default(BotVector);
				playerRec.Heading = 0f;
				playerRec.Combat.Reset();
				playerRec.Vitals.Reset();
				playerRec.InitialMovement = null;
				playerRec.Bot?.ResetForLobby();
			}
		}
		ResetZombieRound();
		Log.Ok("field", "field {0} MATCH OVER (motivo={1})", Id, reason);
	}

	private void InitializeHumanVitals(PlayerRec record)
	{
		if (record.Session != null)
		{
			record.Equipment = ((IsLadder || EquipmentCombatRules.IsBasicMode(FieldInfoFrames.Options925(this))) ? EquipmentCombatBonus.None : EquipmentCombatRules.Resolve(record.Session.EquippedCombatRows()));
			HumanCombatMaximums humanCombatMaximums = HumanCombatVitalsPolicy.Resolve(record.Session.CharLevel, record.Session.Stats[5] + record.Equipment.Hp, record.Session.Stats[6] + record.Equipment.Ap);
			record.Vitals.Initialize(humanCombatMaximums.Hp, humanCombatMaximums.Ap);
		}
	}

	public bool ApplyObjectivePair(short first, short second)
	{
		if (State != 2 || Phase != MatchPhase.Playing)
		{
			return false;
		}
		ObjectivePairA = first;
		ObjectivePairB = second;
		if (first == 0)
		{
			CompleteTeamRound(1, 2);
		}
		else
		{
			if (second != 0)
			{
				return false;
			}
			CompleteTeamRound(0, 2);
		}
		return true;
	}

	public bool ApplyBossTarget(byte reporterSeat, byte targetGroup, ushort value)
	{
		if (State != 2 || Phase != MatchPhase.Playing || Mode != 4)
		{
			return false;
		}
		if (reporterSeat != LeaderSlotA && reporterSeat != LeaderSlotB)
		{
			return false;
		}
		if (targetGroup < 10)
		{
			BossTargetA = value;
		}
		else
		{
			BossTargetB = value;
		}
		return true;
	}

	public void ConfigureLadder(LadderTeams<ClientSession> teams, byte mode)
	{
		IsLadder = true;
		LadderTeams = teams;
		LadderMode = mode;
		Searchable = false;
	}

	private byte? LadderSeatTeam(ClientSession session)
	{
		LadderTeams<ClientSession> ladderTeams = LadderTeams;
		if ((object)ladderTeams != null)
		{
			if (!ladderTeams.TeamA.Contains(session))
			{
				if (!ladderTeams.TeamB.Contains(session))
				{
					return null;
				}
				return 1;
			}
			return 0;
		}
		return null;
	}

	public bool LadderAllReady()
	{
		if (!IsLadder || State != 1)
		{
			return false;
		}
		int num = 0;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Occupied && playerRec.Session != null)
			{
				if (playerRec.Session != Master && !playerRec.LobbyReady)
				{
					return false;
				}
				num++;
			}
		}
		if (num >= 2 && TeamCount(0) > 0)
		{
			return TeamCount(1) > 0;
		}
		return false;
	}

	public LetterDrop AddLetterDrop(byte letter)
	{
		lock (SyncRoot)
		{
			if (_letterDrops.Count >= 32)
			{
				_letterDrops.RemoveAt(0);
			}
			LetterDrop letterDrop = new LetterDrop(++_nextLetterDropId, letter);
			_letterDrops.Add(letterDrop);
			return letterDrop;
		}
	}

	public LetterDrop? ClaimLetterDrop(uint id, long nowMs)
	{
		lock (SyncRoot)
		{
			if (id == _lastClaimedDropId && nowMs - _lastClaimMs < 1500)
			{
				return null;
			}
			int num = _letterDrops.FindIndex((LetterDrop drop) => drop.Id == id);
			if (num < 0 && _letterDrops.Count > 0)
			{
				num = 0;
			}
			if (num < 0)
			{
				return null;
			}
			LetterDrop value = _letterDrops[num];
			_letterDrops.RemoveAt(num);
			_lastClaimedDropId = id;
			_lastClaimMs = nowMs;
			return value;
		}
	}

	public MatchLifecycleTransition AdvanceLifecycle(long now)
	{
		if (State != 2 || now < DeadlineMs)
		{
			return default(MatchLifecycleTransition);
		}
		switch (Phase)
		{
		case MatchPhase.Pre:
			return AdvanceEngageTimeout(now);
		case MatchPhase.Playing:
			if (Mode != 0)
			{
				return AdvancePlayingTimeout(now);
			}
			break;
		case MatchPhase.RoundEnd:
			return AdvanceRoundEnd(now);
		}
		return default(MatchLifecycleTransition);
	}

	private MatchLifecycleTransition AdvanceEngageTimeout(long now)
	{
		if (Mode == 0)
		{
			PlayerRec[] slots = Slots;
			foreach (PlayerRec playerRec in slots)
			{
				if (playerRec.State == 3)
				{
					playerRec.State = 1;
				}
			}
			if (!HasPlayerInState(4))
			{
				return EndLifecycleMatch(1);
			}
		}
		else if (!HasPlayerInState(4))
		{
			return default(MatchLifecycleTransition);
		}
		StartRound(now);
		return new MatchLifecycleTransition(MatchLifecycleEvent.EngageStarted, 0);
	}

	private MatchLifecycleTransition AdvancePlayingTimeout(long now)
	{
		RoundEndReason = 0;
		switch ((GameMode)Mode)
		{
		case GameMode.Golem:
			CompleteTimedTeamRound(Compare(ObjectivePairA, ObjectivePairB), now);
			break;
		case GameMode.TeamDeath:
			CompleteTimedTeamRound(Compare(Score0, Score1), now);
			break;
		case GameMode.Boss:
			CompleteTimedTeamRound(Compare(BossTargetA, BossTargetB), now);
			break;
		case GameMode.Deathmatch:
			SetDeathmatchRoundResult();
			BeginRoundEndTimer(now);
			break;
		case GameMode.Zombie:
			CompleteZombieRoundOnTimeout(now);
			break;
		}
		return new MatchLifecycleTransition(MatchLifecycleEvent.RoundTimedOut, 0);
	}

	private MatchLifecycleTransition AdvanceRoundEnd(long now)
	{
		Round++;
		if (Round > MaxRounds)
		{
			return EndLifecycleMatch(2);
		}
		int num = CountActive(0);
		int num2 = CountActive(1);
		byte mode = Mode;
		if ((mode == 1 || (uint)(mode - 3) <= 1u) ? true : false)
		{
			if (num == 0 || num2 == 0)
			{
				return EndLifecycleMatch(5);
			}
		}
		else
		{
			mode = Mode;
			bool flag = ((mode == 2 || mode == 9) ? true : false);
			if (flag && num + num2 < 2)
			{
				return EndLifecycleMatch(6);
			}
		}
		StartRound(now);
		return new MatchLifecycleTransition(MatchLifecycleEvent.NextRoundStarted, 0);
	}

	private void CompleteTimedTeamRound(byte winner, long now)
	{
		ObjectiveDecided = true;
		if (winner < 2)
		{
			LosingSideWire = ((winner == 0) ? ((byte)1) : ((byte)0));
			if (winner == 0)
			{
				Wins0++;
			}
			else
			{
				Wins1++;
			}
		}
		else
		{
			LosingSideWire = 2;
		}
		BeginRoundEndTimer(now);
	}

	private MatchLifecycleTransition EndLifecycleMatch(byte reason)
	{
		EndMatch(reason);
		return new MatchLifecycleTransition(MatchLifecycleEvent.MatchEnded, reason);
	}

	private bool HasPlayerInState(byte state)
	{
		PlayerRec[] slots = Slots;
		for (int i = 0; i < slots.Length; i++)
		{
			if (slots[i].State == state)
			{
				return true;
			}
		}
		return false;
	}

	private int CountActive(int team)
	{
		int num = 0;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			byte state = playerRec.State;
			bool flag = (uint)(state - 3) <= 1u;
			if (flag && playerRec.Team == team)
			{
				num++;
			}
		}
		return num;
	}

	private static byte Compare(long first, long second)
	{
		if (first <= second)
		{
			if (second <= first)
			{
				return 2;
			}
			return 1;
		}
		return 0;
	}

	private void SelectHostZombie()
	{
		HostZombieSeat = 20;
		_zombieRespawns.Clear();
		PlayerRec[] slots = Slots;
		foreach (PlayerRec obj in slots)
		{
			obj.Zombie = false;
			obj.JoinedInProgress = false;
		}
		if (!IsZombieMode)
		{
			return;
		}
		List<PlayerRec> list = new List<PlayerRec>();
		slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Playing && playerRec.Bot == null)
			{
				list.Add(playerRec);
			}
		}
		if (list.Count != 0)
		{
			PlayerRec playerRec2 = list[ZombieHostPicker(list.Count)];
			playerRec2.Zombie = true;
			HostZombieSeat = (byte)playerRec2.Slot;
			Log.Info("zombie", "field {0} ronda {1}: zombi anfitrión en el asiento {2}", Id, Round, HostZombieSeat);
		}
	}

	private void ResetZombieRound()
	{
		HostZombieSeat = 20;
		_zombieRespawns.Clear();
		PlayerRec[] slots = Slots;
		foreach (PlayerRec obj in slots)
		{
			obj.Zombie = false;
			obj.JoinedInProgress = false;
		}
	}

	private void MarkZombieLateJoin(PlayerRec record)
	{
		if (IsZombieMode)
		{
			record.Zombie = true;
			record.JoinedInProgress = true;
		}
	}

	private DeathReportResult ApplyZombieDeath(PlayerRec victim, int killerSeat, BotVector? deathPosition, long now)
	{
		PlayerRec playerRec = ((killerSeat != victim.Slot) ? RecAt(killerSeat) : null);
		if (playerRec != null && !playerRec.Playing)
		{
			playerRec = null;
		}
		victim.Dead = true;
		bool flag = !victim.Zombie;
		victim.Zombie = true;
		if (playerRec != null && playerRec.Zombie != flag)
		{
			playerRec = null;
		}
		if (playerRec != null)
		{
			playerRec.RoundScore = AddByte(playerRec.RoundScore, 1);
		}
		if (flag)
		{
			Log.Info("zombie", "field {0}: asiento {1} infectado (por {2})", Id, victim.Slot, playerRec?.Slot.ToString() ?? "-");
		}
		EndZombieRoundIfNeeded(now);
		if (Phase == MatchPhase.Playing)
		{
			_zombieRespawns.Add(new ZombieRespawn((byte)victim.Slot, deathPosition ?? victim.Position, now + 3000));
		}
		return new DeathReportResult(Processed: true, victim.RoundScore, playerRec?.RoundScore ?? 0);
	}

	public IReadOnlyList<ZombieRespawn> TakeDueZombieRespawns(long now)
	{
		if (_zombieRespawns.Count == 0)
		{
			return Array.Empty<ZombieRespawn>();
		}
		List<ZombieRespawn> list = new List<ZombieRespawn>();
		for (int num = _zombieRespawns.Count - 1; num >= 0; num--)
		{
			ZombieRespawn item = _zombieRespawns[num];
			if (item.DueMs <= now)
			{
				_zombieRespawns.RemoveAt(num);
				PlayerRec playerRec = RecAt(item.Seat);
				if (Phase == MatchPhase.Playing && playerRec != null && playerRec.Playing && playerRec.Zombie)
				{
					playerRec.Dead = false;
					list.Add(item);
				}
			}
		}
		list.Reverse();
		return list;
	}

	public IReadOnlyList<ZombieRoundOutcome> TakeZombieRoundOutcomes()
	{
		if (_zombieOutcomes.Count == 0)
		{
			return Array.Empty<ZombieRoundOutcome>();
		}
		ZombieRoundOutcome[] result = _zombieOutcomes.ToArray();
		_zombieOutcomes.Clear();
		return result;
	}

	private void EndZombieRoundIfNeeded(long now)
	{
		if (!IsZombieMode || Phase != MatchPhase.Playing || ObjectiveDecided)
		{
			return;
		}
		int num = 0;
		int num2 = 0;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			byte state = playerRec.State;
			if ((uint)(state - 3) <= 1u)
			{
				if (playerRec.Zombie)
				{
					num2++;
				}
				else
				{
					num++;
				}
			}
		}
		if (num == 0 && num2 > 0)
		{
			CompleteZombieRound(survivorsWon: false, 1, now);
		}
		else if (num2 == 0 && num > 0)
		{
			CompleteZombieRound(survivorsWon: true, 3, now);
		}
	}

	private void CompleteZombieRoundOnTimeout(long now)
	{
		bool flag = false;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			byte state = playerRec.State;
			bool flag2 = (uint)(state - 3) <= 1u;
			if (flag2 && !playerRec.Zombie)
			{
				flag = true;
			}
		}
		CompleteZombieRound(flag, (!flag) ? ((byte)1) : ((byte)0), now);
	}

	private void CompleteZombieRound(bool survivorsWon, byte reason, long now)
	{
		if (ObjectiveDecided || Phase != MatchPhase.Playing)
		{
			return;
		}
		ObjectiveDecided = true;
		RoundEndReason = reason;
		LosingSideWire = ((!survivorsWon) ? ((byte)1) : ((byte)0));
		if (survivorsWon)
		{
			Wins0++;
		}
		else
		{
			Wins1++;
		}
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Playing)
			{
				bool flag = playerRec.Zombie != survivorsWon;
				if (flag)
				{
					playerRec.ZombieRoundsWon = AddByte(playerRec.ZombieRoundsWon, 1);
				}
				else
				{
					playerRec.ZombieRoundsLost = AddByte(playerRec.ZombieRoundsLost, 1);
				}
				int num = playerRec.Session?.ActiveCharId ?? 0;
				if (num > 0)
				{
					_zombieOutcomes.Add(new ZombieRoundOutcome(num, flag, playerRec.Zombie, playerRec.RoundScore));
				}
			}
		}
		_zombieRespawns.Clear();
		Log.Ok("zombie", "field {0} ronda {1}: ganan los {2} (motivo {3})", Id, Round, survivorsWon ? "supervivientes" : "zombis", reason);
		BeginRoundEndTimer(now);
	}

	private byte ZombieGamePointOutcome(byte seat)
	{
		PlayerRec playerRec = RecAt(seat);
		if (playerRec == null || LosingSideWire > 1)
		{
			return 3;
		}
		bool flag = LosingSideWire == 0;
		if (playerRec.Zombie == flag)
		{
			return 2;
		}
		return 1;
	}

	public static (int Win, int Lose, int Draw) ZombieMatchOutcome(PlayerRec record)
	{
		if (record.ZombieRoundsWon <= record.ZombieRoundsLost)
		{
			if (record.ZombieRoundsLost <= record.ZombieRoundsWon)
			{
				return (Win: 0, Lose: 0, Draw: 1);
			}
			return (Win: 0, Lose: 1, Draw: 0);
		}
		return (Win: 1, Lose: 0, Draw: 0);
	}

	public bool TryRotateMaster(ClientSession requester, out byte oldSeat, out byte newSeat)
	{
		oldSeat = (newSeat = byte.MaxValue);
		if (Master != requester || Count < 2)
		{
			return false;
		}
		PlayerRec playerRec = FindRec(requester);
		if (playerRec == null)
		{
			return false;
		}
		PlayerRec playerRec2 = null;
		for (int i = 1; i < Slots.Length; i++)
		{
			PlayerRec playerRec3 = Slots[(playerRec.Slot + i) % Slots.Length];
			if (playerRec3.Participant && playerRec3.Session != null)
			{
				playerRec2 = playerRec3;
				break;
			}
		}
		if (playerRec2?.Session == null)
		{
			return false;
		}
		oldSeat = (byte)playerRec.Slot;
		newSeat = (byte)playerRec2.Slot;
		Master = playerRec2.Session;
		MasterSlot = playerRec2.Slot;
		return true;
	}

	public bool TryChangeTeam(ClientSession requester, out byte oldSeat, out byte newSeat)
	{
		oldSeat = (newSeat = byte.MaxValue);
		if (IsClanWar || IsLadder)
		{
			return false;
		}
		PlayerRec playerRec = FindRec(requester);
		if (playerRec == null || playerRec.Observer)
		{
			return false;
		}
		int[] array = ((playerRec.Slot < 10) ? TeamBSeats : TeamASeats);
		int num = Array.FindIndex(array, (int seat) => Slots[seat].State == 0 && Slots[seat].Session == null);
		if (num < 0)
		{
			return false;
		}
		int num2 = array[num];
		PlayerRec target = Slots[num2];
		CopyRecord(playerRec, target);
		oldSeat = (byte)playerRec.Slot;
		newSeat = (byte)num2;
		ClearRecord(playerRec);
		requester.FieldSeat = newSeat;
		requester.FieldObjectIndex = newSeat;
		if (Master == requester)
		{
			MasterSlot = num2;
		}
		ResetLobbyReady();
		return true;
	}

	public ForcedTeamChangeResult ForceChangeTeam(byte sourceSeat, out byte newSeat)
	{
		newSeat = sourceSeat;
		if (sourceSeat >= Slots.Length)
		{
			return ForcedTeamChangeResult.Ignored;
		}
		if (IsClanWar || IsLadder)
		{
			return ForcedTeamChangeResult.Denied;
		}
		PlayerRec playerRec = Slots[sourceSeat];
		byte state = playerRec.State;
		if ((uint)(state - 1) > 1u)
		{
			return ForcedTeamChangeResult.Ignored;
		}
		int num = ((sourceSeat < 10) ? 10 : 0);
		int num2 = ((sourceSeat < 10) ? Slots.Length : 10);
		int num3 = -1;
		for (int i = num; i < num2; i++)
		{
			if (Slots[i].State == 0 && Slots[i].Session == null)
			{
				num3 = i;
				break;
			}
		}
		if (num3 < 0)
		{
			return ForcedTeamChangeResult.Denied;
		}
		ClientSession session = playerRec.Session;
		CopyRecord(playerRec, Slots[num3]);
		ClearRecord(playerRec);
		newSeat = (byte)num3;
		if (session != null)
		{
			session.FieldSeat = newSeat;
			session.FieldObjectIndex = newSeat;
		}
		if (MasterSlot == sourceSeat)
		{
			MasterSlot = num3;
		}
		return ForcedTeamChangeResult.Changed;
	}

	public bool TrySetSlotLock(ClientSession requester, byte seat, bool locked)
	{
		if (Master != requester || !IsUsableTeamSeat(seat))
		{
			return false;
		}
		PlayerRec playerRec = Slots[seat];
		if (locked && playerRec.State == 0 && playerRec.Session == null)
		{
			if (AvailableSeatsInGroup(seat) <= 1)
			{
				return false;
			}
			playerRec.State = 5;
			MaxPlayers--;
			return true;
		}
		if (!locked && playerRec.State == 5 && playerRec.Session == null)
		{
			playerRec.State = 0;
			MaxPlayers++;
			return true;
		}
		return false;
	}

	public void ResetLobbyReady()
	{
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.State == 2)
			{
				playerRec.State = 1;
			}
		}
	}

	private static bool IsUsableTeamSeat(byte seat)
	{
		if (seat < 18)
		{
			if (seat != 8)
			{
				return seat != 9;
			}
			return false;
		}
		return false;
	}

	private int AvailableSeatsInGroup(byte seat)
	{
		int num = ((Mode != 0) ? ((seat >= 10) ? 10 : 0) : 0);
		int num2 = ((Mode == 0) ? Slots.Length : (num + 10));
		int num3 = 0;
		for (int i = num; i < num2 && i < Slots.Length; i++)
		{
			if (IsUsableTeamSeat((byte)i) && Slots[i].State != 5)
			{
				num3++;
			}
		}
		return num3;
	}

	private static void CopyRecord(PlayerRec source, PlayerRec target)
	{
		target.Session = source.Session;
		target.State = source.State;
		target.WeaponState = source.WeaponState;
		target.Dead = source.Dead;
		target.RoundScore = source.RoundScore;
		target.CounterA = source.CounterA;
		target.CounterB = source.CounterB;
		target.ResultPoints = source.ResultPoints;
		target.VoteState = source.VoteState;
		target.Cause = source.Cause;
	}

	private static void ClearRecord(PlayerRec record)
	{
		record.Session = null;
		record.State = 0;
		record.WeaponState = 1;
		record.Dead = false;
		record.RoundScore = 0;
		record.CounterA = 0;
		record.CounterB = 0;
		record.ResultPoints = 0u;
		record.VoteState = 0;
		record.Cause = 0;
	}

	public FieldVoteTransition ProcessVote(byte choice, byte senderSeat, byte targetSeat, string? reason, long nowMs)
	{
		if (_voteActive)
		{
			if (choice == 0)
			{
				return new FieldVoteTransition(FieldVoteStatus.AlreadyActive, Opened: false, null);
			}
			return CastVote(choice, senderSeat, _voteTargetSeat, nowMs);
		}
		if (IsClanWar)
		{
			return new FieldVoteTransition(FieldVoteStatus.Inactive, Opened: false, null);
		}
		PlayerRec playerRec = RecAt(senderSeat);
		if (playerRec == null || playerRec.VoteState != 0)
		{
			return new FieldVoteTransition(FieldVoteStatus.AlreadyVoted, Opened: false, null);
		}
		ExpireVotePenalties(nowMs);
		_votePenaltySlot = FindFreePenaltySlot();
		if (_votePenaltySlot == 10)
		{
			return new FieldVoteTransition(FieldVoteStatus.PenaltyTableFull, Opened: false, null);
		}
		if (senderSeat != MasterSlot)
		{
			return new FieldVoteTransition(FieldVoteStatus.MasterOnly, Opened: false, null);
		}
		if (CountPlaying() < 3)
		{
			return new FieldVoteTransition(FieldVoteStatus.NotEnoughPlayers, Opened: false, null);
		}
		_voteActive = true;
		_voteDeadlineMs = nowMs + 60000;
		_voteTargetSeat = targetSeat;
		if (reason != null)
		{
			_voteReason = reason;
		}
		playerRec.VoteState = 1;
		return new FieldVoteTransition(FieldVoteStatus.Success, Opened: true, null);
	}

	public FieldVoteFinal? TickVote(long nowMs)
	{
		ExpireVotePenalties(nowMs);
		if (!_voteActive)
		{
			return null;
		}
		return TallyVote(nowMs);
	}

	public FieldVoteFinal? CancelVoteForDeparture(byte departedSeat)
	{
		if (!_voteActive || departedSeat != _voteTargetSeat)
		{
			return null;
		}
		PlayerRec[] slots = Slots;
		for (int i = 0; i < slots.Length; i++)
		{
			slots[i].VoteState = 0;
		}
		_voteActive = false;
		return new FieldVoteFinal(1, 0, 0, 0, 0, _voteTargetSeat, PenaltyApplied: false);
	}

	public bool IsVotePenalized(ClientSession session, long nowMs)
	{
		ExpireVotePenalties(nowMs);
		string text = VoteIdentity(session);
		for (int i = 0; i < 10; i++)
		{
			if (_votePenaltyIdentity[i] == text && _votePenaltyDeadlineMs[i] > nowMs)
			{
				return true;
			}
		}
		return false;
	}

	private FieldVoteTransition CastVote(byte choice, byte senderSeat, byte expectedTarget, long nowMs)
	{
		if (!_voteActive)
		{
			return new FieldVoteTransition(FieldVoteStatus.Inactive, Opened: false, null);
		}
		PlayerRec playerRec = RecAt(senderSeat);
		if (playerRec == null || playerRec.VoteState != 0)
		{
			return new FieldVoteTransition(FieldVoteStatus.AlreadyVoted, Opened: false, null);
		}
		if (_voteTargetSeat != expectedTarget)
		{
			return new FieldVoteTransition(FieldVoteStatus.TargetMismatch, Opened: false, null);
		}
		if (senderSeat == _voteTargetSeat)
		{
			return new FieldVoteTransition(FieldVoteStatus.TargetCannotVote, Opened: false, null);
		}
		playerRec.VoteState = choice;
		FieldVoteFinal final = TallyVote(nowMs);
		return new FieldVoteTransition(FieldVoteStatus.Success, Opened: false, final);
	}

	private FieldVoteFinal? TallyVote(long nowMs)
	{
		byte b = 0;
		byte b2 = 0;
		byte b3 = 0;
		byte b4 = 0;
		PlayerRec[] slots = Slots;
		foreach (PlayerRec playerRec in slots)
		{
			if (playerRec.Playing)
			{
				b++;
				if (playerRec.VoteState == 1)
				{
					b2++;
				}
				else if (playerRec.VoteState == 2)
				{
					b3++;
				}
				else if (playerRec.VoteState == 3)
				{
					b4++;
				}
			}
		}
		if (nowMs < _voteDeadlineMs && b2 + b3 + b4 < b - 1)
		{
			return null;
		}
		return FinalizeVote(b, b2, b3, b4, nowMs);
	}

	private FieldVoteFinal FinalizeVote(byte eligible, byte yes, byte no, byte abstain, long nowMs)
	{
		PlayerRec[] slots = Slots;
		for (int i = 0; i < slots.Length; i++)
		{
			slots[i].VoteState = 0;
		}
		PlayerRec playerRec = RecAt(_voteTargetSeat);
		bool flag = eligible <= (yes + no) * 2 && no < yes && playerRec?.State != 0;
		if (flag && playerRec?.Session != null && _votePenaltySlot < 10)
		{
			_votePenaltyIdentity[_votePenaltySlot] = VoteIdentity(playerRec.Session);
			_votePenaltyDeadlineMs[_votePenaltySlot] = nowMs + 1800000;
		}
		FieldVoteFinal result = new FieldVoteFinal(0, eligible, yes, no, abstain, _voteTargetSeat, flag);
		_voteActive = false;
		return result;
	}

	private byte FindFreePenaltySlot()
	{
		for (byte b = 0; b < 10; b++)
		{
			if (_votePenaltyIdentity[b] == null)
			{
				return b;
			}
		}
		return 10;
	}

	private void ExpireVotePenalties(long nowMs)
	{
		for (int i = 0; i < 10; i++)
		{
			if (_votePenaltyIdentity[i] != null && _votePenaltyDeadlineMs[i] < nowMs)
			{
				_votePenaltyIdentity[i] = null;
				_votePenaltyDeadlineMs[i] = 0L;
			}
		}
	}

	private static string VoteIdentity(ClientSession session)
	{
		if (string.IsNullOrEmpty(session.UserId))
		{
			if (session.Game == null)
			{
				return $"slot:{session.Slot}";
			}
			return session.Game.UserId.ToString();
		}
		return session.UserId;
	}

	public RoomListSnapshot CaptureRoomListSnapshot()
	{
		lock (SyncRoot)
		{
			return new RoomListSnapshot((ushort)Id, !string.IsNullOrEmpty(Password), State == 2, MapId, Mode, MinLevel, MaxLevel, LevelRangeCode, Round, MaxRounds, (byte)Count, MaxPlayers, (Master?.Game?.UserId).GetValueOrDefault(), (ushort)((MasterSlot >= 0) ? ((uint)MasterSlot) : 0u), Name, 0, LevelGroup925(), Master?.UdpObservedEndpoint, Master?.UdpAdvertisedEndpoint ?? Master?.UdpObservedEndpoint, IsClanWar925(), RoomRosterFrames.PowerUserFlag925(Master) == 1);
		}
	}

	private bool IsClanWar925()
	{
		byte[] createRecord = CreateRecord925;
		if (createRecord != null && createRecord.Length > 252)
		{
			return CreateRecord925[252] == 3;
		}
		return false;
	}

	private byte LevelGroup925()
	{
		if (Mode == 0)
		{
			return 0;
		}
		byte[] createRecord = CreateRecord925;
		if (createRecord == null || createRecord.Length <= 252)
		{
			return 1;
		}
		return CreateRecord925[252];
	}
}
