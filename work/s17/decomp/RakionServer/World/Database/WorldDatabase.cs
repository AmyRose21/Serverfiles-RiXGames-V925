using System;
using System.Collections.Generic;
using System.Data;
using System.Data.Common;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using MySqlConnector;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public sealed class WorldDatabase
{
	public sealed record AchievementState(Dictionary<AchievementCounterKey, long> Counters, List<AchievementCompletion> Completions, ushort Title);

	private sealed record PaymentResolution(byte FailureStatus, int Cost, int CouponRowId = 0, int CouponItemId = 0, int LoggedDiscount = 0);

	private sealed record PaymentQuoteRequest(int UserId, CharacterPayment Payment, int BaseCost, bool PayCash, bool FreePowerUserCard = false);

	private sealed record StateClearData(int Level, byte Class, int LevelPoint, int StatsTotal, int PowerLevelPoint, int Cash);

	public sealed class Account
	{
		public string Id = "";

		public int Authority;

		public int Country;

		public bool Banned;
	}

	public sealed class GameInfo
	{
		public int Id;

		public string Name = "";

		public string CharName = "";

		public string BuddyName = "";

		public bool TutorialClear;

		public int Gold;

		public bool Ban;

		public string BanReason = "";

		public int PowerLevelPoint;

		public uint PowerTimeMarker;

		public uint CurrentMinuteMarker;

		public bool PuActive;

		public DateTime? PuExpiresAt;

		public byte Bag = 1;

		public byte CharacterSlots = 3;

		public uint StageLevelFreeMarker;

		public int ClanId;

		public byte ClanGrade;
	}

	private sealed record CharacterDeleteRow(string Name, byte Level, bool Used, int AgeDays, string ActiveName, string AccountName, string StoredKey, bool KeyIsRecent);

	private sealed record CharacterDeleteTarget(int UserId, int CharacterId, CharacterDeleteRow Row);

	private enum EconomyLedgerKind : byte
	{
		Purchase,
		Sale
	}

	private sealed record EconomyLedgerEntry(int UserId, int CharacterId, int ItemId, int Amount, int PreviousBalance, int CurrentBalance, bool Cash, EconomyLedgerKind Kind = EconomyLedgerKind.Purchase, int Level = 0, long Experience = 0L, string CouponLogId = "");

	private sealed record LockedEnchantItem(int RowId, int ItemId, int Serial, int Level, int Slot, int CharacterId);

	private sealed record EntitlementAccount(int Gold, int Cash, byte Bag, byte CharacterSlots, byte CharacterClass);

	private sealed record PotionPurchaseAccount(int Gold, int Cash, byte PotionSlots, byte CharacterClass);

	private sealed record StagePurchaseAccount(int Gold, int Cash, byte Level, byte CharacterClass);

	private sealed record ItemOffer(bool PayCash, int Price);

	private readonly record struct PotionLimit(int Count, bool AlreadyPlaced);

	private sealed class PotionCells
	{
		private readonly IReadOnlyList<int>? _activeCounts;

		private readonly IReadOnlyList<int>? _boxCounts;

		private readonly Dictionary<int, (bool Active, int Slot)> _last = new Dictionary<int, (bool, int)>();

		private readonly HashSet<int> _placed = new HashSet<int>();

		private readonly IReadOnlyList<int> _activeItems;

		private readonly IReadOnlyList<int> _boxItems;

		public PotionCells(IReadOnlyList<int> activeItems, IReadOnlyList<int>? activeCounts, IReadOnlyList<int> boxItems, IReadOnlyList<int>? boxCounts)
		{
			_activeItems = activeItems;
			_activeCounts = activeCounts;
			_boxItems = boxItems;
			_boxCounts = boxCounts;
			for (int i = 0; i < activeItems.Count && i < 23; i++)
			{
				if (IsPotionItem(activeItems[i]))
				{
					_last[activeItems[i]] = (true, i);
				}
			}
			for (int j = 0; j < boxItems.Count && j < 120; j++)
			{
				if (IsPotionItem(boxItems[j]))
				{
					_last[boxItems[j]] = (false, j);
				}
			}
		}

		public PotionLimit Limit(bool active, int slot)
		{
			int num = (active ? _activeItems[slot] : _boxItems[slot]);
			IReadOnlyList<int> readOnlyList = (active ? _activeCounts : _boxCounts);
			bool alreadyPlaced = !_placed.Add(num);
			(bool, int) tuple = _last[num];
			bool flag = active;
			return new PotionLimit(((tuple.Item1 != flag || tuple.Item2 != slot) && readOnlyList != null && slot < readOnlyList.Count) ? Math.Max(1, readOnlyList[slot]) : 0, alreadyPlaced);
		}
	}

	private sealed record StoredItem(int Id, int Slot, int Level, int LimitTime);

	private sealed record LegacyBoxItem(int Id, int UserId, int ItemId, int LimitTime, int Level, int? BoxSlot, int QSlot, int Type, int ActiveCharacterId);

	private readonly record struct PostedItem(int Level, int LimitTime, int PeriodStart, long Exp, bool Posted, int Appearance);

	private sealed record PowerUserState(int Gold, int Points, long PowerTime);

	private sealed record PowerUserLogEntry(int UserId, byte Mode, int Cost, long PreviousMarker, uint CurrentMarker, int PreviousPoints, int CurrentPoints, DateTime ExpiresAt, long? CouponLogId);

	private readonly record struct PendingPresent(int PendingId, int ItemId, int Level, int LimitTime, int PeriodStart, long Exp, bool Posted, int Appearance, byte[]? Sockets, byte[]? Grade);

	private sealed record StageLevelFreeAccount(int Gold, int Cash, long MinuteMarker, long NowMarker, byte CharacterClass);

	private sealed record StoragePurchaseState(StoragePurchaseCommand Request, PaymentResolution Payment, int Balance);

	private sealed record StorageSaleItem(int Level, long Experience);

	public readonly record struct TicketBalance(uint Free, uint Event);

	private volatile bool _achievementSchemaReady;

	private const int RenameCost = 3000;

	private const string SheetSelect = "SELECT c.id,COALESCE(c.name,''),COALESCE(m.charname,''),(SELECT COUNT(*) FROM usergameinfo x WHERE x.clanid=c.id),(SELECT COUNT(*)+1 FROM claninfo r WHERE r.exp>c.exp OR (r.exp=c.exp AND r.id<c.id)),c.win,c.lose,c.draw,c.exp,c.emblem_bg,c.emblem_ribbon,c.emblem_pattern,c.notice,c.intro,COALESCE(c.point,0) FROM claninfo c LEFT JOIN usergameinfo m ON m.id=c.masterid ";

	private const string ClanWarLedgerSql = "CREATE TABLE IF NOT EXISTS clan_war_ledger (match_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,clan_id INT NOT NULL,win TINYINT UNSIGNED NOT NULL,lose TINYINT UNSIGNED NOT NULL,draw TINYINT UNSIGNED NOT NULL,exp INT NOT NULL,players TINYINT UNSIGNED NOT NULL,created_at DATETIME(6) NOT NULL,PRIMARY KEY(match_id,clan_id)) ENGINE=InnoDB";

	private readonly string _conn;

	private readonly string _userConn;

	private static readonly string CharSelectColumns = "id,userid,name,used,auth,Class,level,win,lose,draw,exp,levelpoint,slot,hit1,hit2,hit3,hit4,chit,hp,ap,attackspeed,speed,maxcp,rankgrade,totalrank,classrank,potionslot,IF(statextension>((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())),statextension,0)," + TimedEffectColumns + ",advance,IF(statbuffexpiry>((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())),statbuff,0),IF(statbuffexpiry>((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())),statbuffexpiry,0)";

	private const string MinuteMarkerNow = "((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))";

	private const string StatExtensionActiveColumn = "IF(statextension>((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())),statextension,0)";

	private const string EventPointColumn = "eventpoint";

	private const string ClanPointColumn = "clanpoint";

	private const string GamePointSettlementTableSql = "CREATE TABLE IF NOT EXISTS game_point_settlement_ledger (match_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,round_no TINYINT UNSIGNED NOT NULL,character_id INT NOT NULL,usergameinfo_id INT NOT NULL,exp INT UNSIGNED NOT NULL,gold INT UNSIGNED NOT NULL,exp_before BIGINT NOT NULL,exp_after BIGINT NOT NULL,level_before TINYINT UNSIGNED NOT NULL,level_after TINYINT UNSIGNED NOT NULL,level_point_before TINYINT UNSIGNED NOT NULL,level_point_after TINYINT UNSIGNED NOT NULL,created_at DATETIME(6) NOT NULL,PRIMARY KEY(match_id,round_no,character_id)) ENGINE=InnoDB";

	private const string GamePointCellSettlementTableSql = "CREATE TABLE IF NOT EXISTS game_point_cell_settlement_ledger (match_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,round_no TINYINT UNSIGNED NOT NULL,character_id INT NOT NULL,cell_index TINYINT UNSIGNED NOT NULL,slot_no TINYINT UNSIGNED NOT NULL,row_id INT NOT NULL,item_id INT NOT NULL,reported_exp INT UNSIGNED NOT NULL,applied_exp INT UNSIGNED NOT NULL,level_before TINYINT UNSIGNED NOT NULL,level_after TINYINT UNSIGNED NOT NULL,exp_before BIGINT NOT NULL,exp_after BIGINT NOT NULL,PRIMARY KEY(match_id,round_no,character_id,cell_index)) ENGINE=InnoDB";

	private const int PotionPoolSlot = 119;

	private const string RankedCharacter = "auth NOT IN (2,10,52)";

	private DateOnly _killSnapshotDay;

	private const string LadderRecordSql = "CREATE TABLE IF NOT EXISTS ladder_record (character_id INT NOT NULL,level TINYINT UNSIGNED NOT NULL DEFAULT 1,points INT UNSIGNED NOT NULL DEFAULT 0,wins SMALLINT UNSIGNED NOT NULL DEFAULT 0,losses SMALLINT UNSIGNED NOT NULL DEFAULT 0,draws SMALLINT UNSIGNED NOT NULL DEFAULT 0,disconnects SMALLINT UNSIGNED NOT NULL DEFAULT 0,streak SMALLINT NOT NULL DEFAULT 0,updated_at DATETIME(6) NOT NULL,PRIMARY KEY(character_id),KEY ix_ladder_points(points)) ENGINE=InnoDB";

	private const string LadderLedgerSql = "CREATE TABLE IF NOT EXISTS ladder_match_ledger (match_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,character_id INT NOT NULL,outcome TINYINT UNSIGNED NOT NULL,points_before INT UNSIGNED NOT NULL,points_after INT UNSIGNED NOT NULL,created_at DATETIME(6) NOT NULL,PRIMARY KEY(match_id,character_id)) ENGINE=InnoDB";

	private const string LadderColumns = "level,points,wins,losses,draws,disconnects,streak";

	private const string LetterStateSql = "SELECT eventpoint, eventletters, eventword0, eventword1, eventword2 FROM usergameinfo WHERE id=@u";

	private const string MatchSettlementTableSql = "CREATE TABLE IF NOT EXISTS match_settlement_ledger (match_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,character_id INT NOT NULL,win TINYINT UNSIGNED NOT NULL,lose TINYINT UNSIGNED NOT NULL,draw TINYINT UNSIGNED NOT NULL,created_at DATETIME(6) NOT NULL,PRIMARY KEY(match_id,character_id)) ENGINE=InnoDB";

	private const int MaxPowerUserDays = 1095;

	private const int PresentKeepDays = 30;

	public const int PresentPageSize = 10;

	private const string PresentExpiryMarker = "(((TO_DAYS(added_time)*24+HOUR(added_time))*60+MINUTE(added_time))+@keep*1440)";

	private static readonly string MaterialColumns = string.Join(",", from i in Enumerable.Range(0, DecomposeRules.Materials.Length)
		select "m" + i);

	private const string StageSettlementTableSql = "CREATE TABLE IF NOT EXISTS stage_result_settlement_ledger (run_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,character_id INT NOT NULL,usergameinfo_id INT NOT NULL,stage_id TINYINT UNSIGNED NOT NULL,rank_value TINYINT UNSIGNED NOT NULL,reported_exp INT UNSIGNED NOT NULL,reported_gold INT UNSIGNED NOT NULL,metric_a INT UNSIGNED NOT NULL DEFAULT 0,metric_b INT UNSIGNED NOT NULL DEFAULT 0,metric_c INT UNSIGNED NOT NULL DEFAULT 0,applied_exp INT UNSIGNED NOT NULL,applied_gold INT UNSIGNED NOT NULL,exp_after BIGINT NOT NULL,level_before TINYINT UNSIGNED NOT NULL,level_after TINYINT UNSIGNED NOT NULL,level_point_after TINYINT UNSIGNED NOT NULL,gold_after INT UNSIGNED NOT NULL,best_rank_after TINYINT UNSIGNED NOT NULL,created_at DATETIME(6) NOT NULL,PRIMARY KEY(run_id,character_id)) ENGINE=InnoDB";

	private const string StageCellSettlementTableSql = "CREATE TABLE IF NOT EXISTS stage_result_cell_settlement_ledger (run_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,character_id INT NOT NULL,cell_index TINYINT UNSIGNED NOT NULL,slot_no TINYINT UNSIGNED NOT NULL,row_id INT NOT NULL,item_id INT NOT NULL,reported_exp INT UNSIGNED NOT NULL,applied_exp INT UNSIGNED NOT NULL,level_before TINYINT UNSIGNED NOT NULL,level_after TINYINT UNSIGNED NOT NULL,exp_before BIGINT NOT NULL,exp_after BIGINT NOT NULL,PRIMARY KEY(run_id,character_id,cell_index)) ENGINE=InnoDB";

	private static readonly string[] AllocatableStatColumns = new string[10] { "hit1", "hit2", "hit3", "hit4", "chit", "hp", "ap", "attackspeed", "speed", "maxcp" };

	private static readonly string[] AllocationStatColumns = new string[10] { "hit1", "hit2", "hit3", "hit4", "chit", "hp", "ap", "attackspeed", "speed", "maxcp" };

	private const string StatBuffColumns = "IF(statbuffexpiry>((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())),statbuff,0),IF(statbuffexpiry>((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())),statbuffexpiry,0)";

	private static string TimedEffectColumns => string.Join(",", TimedEffectRules.All.Select((TimedEffect effect) => $"IF({TimedEffectRules.Column(effect)}>{"((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))"},{TimedEffectRules.Column(effect)},0)"));

	private static Task EnsureAccessBanSchemaAsync(MySqlConnection connection)
	{
		return Exec(connection, "CREATE TABLE IF NOT EXISTS ip_ban(ip VARCHAR(45) NOT NULL PRIMARY KEY,reason VARCHAR(200) NOT NULL,operator_id VARCHAR(64) NOT NULL,created_at DATETIME(6) NOT NULL) ENGINE=InnoDB");
	}

	public async Task<AccessBanKind> CheckAccessBanAsync(string account, string ip)
	{
		_ = 5;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			AccessBanKind result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT EXISTS(SELECT 1 FROM usergameinfo WHERE name=@account AND ban<>0),EXISTS(SELECT 1 FROM ip_ban WHERE ip=@ip)", connection);
				AccessBanKind accessBanKind2;
				try
				{
					command.Parameters.AddWithValue("@account", account);
					command.Parameters.AddWithValue("@ip", AccessBan.NormalizeIp(ip) ?? ip);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					AccessBanKind accessBanKind;
					try
					{
						accessBanKind = ((await reader.ReadAsync()) ? AccessBan.Classify(reader.GetBoolean(0), reader.GetBoolean(1)) : AccessBanKind.None);
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
					accessBanKind2 = accessBanKind;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = accessBanKind2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "CheckAccessBanAsync('{0}'): {1}", account, ex.Message);
			return AccessBanKind.None;
		}
	}

	public async Task SynchronizeAchievementCatalogAsync(AchievementCatalog catalog)
	{
		MySqlConnection connection = new MySqlConnection(_conn);
		try
		{
			await connection.OpenAsync();
			await Exec(connection, "CREATE TABLE IF NOT EXISTS achievementdefinition_v925 (id INT NOT NULL PRIMARY KEY,display_index INT NOT NULL,category_id INT NOT NULL,title VARCHAR(255) NOT NULL,description_text TEXT NOT NULL,target_count INT NOT NULL,points INT NOT NULL,visible_flag TINYINT(1) NOT NULL,effect_id INT NOT NULL,only_same TINYINT(1) NOT NULL,achievement_type INT NOT NULL,terms1 VARCHAR(128) NOT NULL,terms2 VARCHAR(128) NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
			await Exec(connection, "CREATE TABLE IF NOT EXISTS subachievementdefinition_v925 (id INT NOT NULL PRIMARY KEY,description_text TEXT NOT NULL,target_count INT NOT NULL,only_same TINYINT(1) NOT NULL,achievement_type INT NOT NULL,terms1 VARCHAR(128) NOT NULL,terms2 VARCHAR(128) NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
			await Exec(connection, "CREATE TABLE IF NOT EXISTS achievementeffect_v925 (id INT NOT NULL PRIMARY KEY,description_text VARCHAR(255) NOT NULL,basic_value DECIMAL(10,3) NOT NULL,range_value DECIMAL(10,3) NOT NULL,special_value DECIMAL(10,3) NOT NULL,grip_value DECIMAL(10,3) NOT NULL,cell_destruction_value DECIMAL(10,3) NOT NULL,max_energy_value DECIMAL(10,3) NOT NULL,max_armor_value DECIMAL(10,3) NOT NULL,attack_speed_value DECIMAL(10,3) NOT NULL,move_speed_value DECIMAL(10,3) NOT NULL,max_cell_point_value DECIMAL(10,3) NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
			MySqlCommand main = new MySqlCommand("INSERT INTO achievementdefinition_v925(id,display_index,category_id,title,description_text,target_count,points,visible_flag,effect_id,only_same,achievement_type,terms1,terms2) VALUES(@id,@index,@category,@title,@desc,@target,@points,@visible,@effect,@same,@type,@t1,@t2) ON DUPLICATE KEY UPDATE display_index=VALUES(display_index),category_id=VALUES(category_id),title=VALUES(title),description_text=VALUES(description_text),target_count=VALUES(target_count),points=VALUES(points),visible_flag=VALUES(visible_flag),effect_id=VALUES(effect_id),only_same=VALUES(only_same),achievement_type=VALUES(achievement_type),terms1=VALUES(terms1),terms2=VALUES(terms2)", connection);
			try
			{
				foreach (AchievementDefinition item in catalog.Main)
				{
					main.Parameters.Clear();
					main.Parameters.AddWithValue("@id", item.Id);
					main.Parameters.AddWithValue("@index", item.Index);
					main.Parameters.AddWithValue("@category", item.Category);
					main.Parameters.AddWithValue("@title", item.Title);
					main.Parameters.AddWithValue("@desc", item.Description);
					main.Parameters.AddWithValue("@target", item.TargetCount);
					main.Parameters.AddWithValue("@points", item.Points);
					main.Parameters.AddWithValue("@visible", item.Visible);
					main.Parameters.AddWithValue("@effect", item.EffectId);
					main.Parameters.AddWithValue("@same", item.OnlySame);
					main.Parameters.AddWithValue("@type", item.Type);
					main.Parameters.AddWithValue("@t1", item.Terms1);
					main.Parameters.AddWithValue("@t2", item.Terms2);
					await main.ExecuteNonQueryAsync();
				}
				MySqlCommand sub = new MySqlCommand("INSERT INTO subachievementdefinition_v925(id,description_text,target_count,only_same,achievement_type,terms1,terms2) VALUES(@id,@desc,@target,@same,@type,@t1,@t2) ON DUPLICATE KEY UPDATE description_text=VALUES(description_text),target_count=VALUES(target_count),only_same=VALUES(only_same),achievement_type=VALUES(achievement_type),terms1=VALUES(terms1),terms2=VALUES(terms2)", connection);
				try
				{
					foreach (SubAchievementDefinition item2 in catalog.Sub)
					{
						sub.Parameters.Clear();
						sub.Parameters.AddWithValue("@id", item2.Id);
						sub.Parameters.AddWithValue("@desc", item2.Description);
						sub.Parameters.AddWithValue("@target", item2.TargetCount);
						sub.Parameters.AddWithValue("@same", item2.OnlySame);
						sub.Parameters.AddWithValue("@type", item2.Type);
						sub.Parameters.AddWithValue("@t1", item2.Terms1);
						sub.Parameters.AddWithValue("@t2", item2.Terms2);
						await sub.ExecuteNonQueryAsync();
					}
					MySqlCommand effect = new MySqlCommand("INSERT INTO achievementeffect_v925(id,description_text,basic_value,range_value,special_value,grip_value,cell_destruction_value,max_energy_value,max_armor_value,attack_speed_value,move_speed_value,max_cell_point_value) VALUES(@id,@desc,@basic,@range,@special,@grip,@cell,@energy,@armor,@attack,@move,@point) ON DUPLICATE KEY UPDATE description_text=VALUES(description_text),basic_value=VALUES(basic_value),range_value=VALUES(range_value),special_value=VALUES(special_value),grip_value=VALUES(grip_value),cell_destruction_value=VALUES(cell_destruction_value),max_energy_value=VALUES(max_energy_value),max_armor_value=VALUES(max_armor_value),attack_speed_value=VALUES(attack_speed_value),move_speed_value=VALUES(move_speed_value),max_cell_point_value=VALUES(max_cell_point_value)", connection);
					try
					{
						foreach (AchievementEffectDefinition effect2 in catalog.Effects)
						{
							effect.Parameters.Clear();
							effect.Parameters.AddWithValue("@id", effect2.Id);
							effect.Parameters.AddWithValue("@desc", effect2.Description);
							effect.Parameters.AddWithValue("@basic", effect2.Basic);
							effect.Parameters.AddWithValue("@range", effect2.Range);
							effect.Parameters.AddWithValue("@special", effect2.Special);
							effect.Parameters.AddWithValue("@grip", effect2.Grip);
							effect.Parameters.AddWithValue("@cell", effect2.CellDestruction);
							effect.Parameters.AddWithValue("@energy", effect2.MaxEnergy);
							effect.Parameters.AddWithValue("@armor", effect2.MaxArmor);
							effect.Parameters.AddWithValue("@attack", effect2.AttackSpeed);
							effect.Parameters.AddWithValue("@move", effect2.MoveSpeed);
							effect.Parameters.AddWithValue("@point", effect2.MaxCellPoint);
							await effect.ExecuteNonQueryAsync();
						}
					}
					finally
					{
						if (effect != null)
						{
							await effect.DisposeAsync();
						}
					}
				}
				finally
				{
					if (sub != null)
					{
						await sub.DisposeAsync();
					}
				}
			}
			finally
			{
				if (main != null)
				{
					await main.DisposeAsync();
				}
			}
		}
		finally
		{
			if (connection != null)
			{
				await connection.DisposeAsync();
			}
		}
	}

	private async Task EnsureAchievementSchemaAsync(MySqlConnection connection)
	{
		if (!_achievementSchemaReady)
		{
			await Exec(connection, "CREATE TABLE IF NOT EXISTS achievement_counter_v925 ( gameinfo_id INT NOT NULL, achievement_type INT NOT NULL, terms1 VARCHAR(32) NOT NULL DEFAULT '', terms2 VARCHAR(32) NOT NULL DEFAULT '', value BIGINT NOT NULL DEFAULT 0, PRIMARY KEY (gameinfo_id, achievement_type, terms1, terms2)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
			await Exec(connection, "CREATE TABLE IF NOT EXISTS achievement_done_v925 ( gameinfo_id INT NOT NULL, is_sub TINYINT(1) NOT NULL, achievement_id INT NOT NULL, completed_at DATETIME NOT NULL, PRIMARY KEY (gameinfo_id, is_sub, achievement_id)) ENGINE=InnoDB");
			await Exec(connection, "CREATE TABLE IF NOT EXISTS achievement_title_v925 ( gameinfo_id INT NOT NULL PRIMARY KEY, title_id INT NOT NULL DEFAULT 0) ENGINE=InnoDB");
			_achievementSchemaReady = true;
		}
	}

	public Task<bool> AddAchievementCounterAsync(int gameInfoId, AchievementCounterKey key, long amount)
	{
		return UpsertAchievementCounterAsync(gameInfoId, key, amount, "value=value+VALUES(value)");
	}

	public Task<bool> RaiseAchievementCounterAsync(int gameInfoId, AchievementCounterKey key, long value)
	{
		return UpsertAchievementCounterAsync(gameInfoId, key, value, "value=GREATEST(value,VALUES(value))");
	}

	private async Task<bool> UpsertAchievementCounterAsync(int gameInfoId, AchievementCounterKey key, long value, string update)
	{
		if (gameInfoId <= 0 || value <= 0)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				await EnsureAchievementSchemaAsync(connection);
				MySqlCommand command = new MySqlCommand("INSERT INTO achievement_counter_v925(gameinfo_id,achievement_type,terms1,terms2,value) VALUES(@g,@t,@a,@b,@v) ON DUPLICATE KEY UPDATE " + update, connection);
				bool flag;
				try
				{
					command.Parameters.AddWithValue("@g", gameInfoId);
					command.Parameters.AddWithValue("@t", key.Type);
					command.Parameters.AddWithValue("@a", key.Terms1);
					command.Parameters.AddWithValue("@b", key.Terms2);
					command.Parameters.AddWithValue("@v", value);
					await command.ExecuteNonQueryAsync();
					flag = true;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("achievement", "contador {0}/{1}/{2} cuenta={3}: {4}", key.Type, key.Terms1, key.Terms2, gameInfoId, ex.Message);
			return false;
		}
	}

	public async Task<AchievementState?> LoadAchievementStateAsync(int gameInfoId)
	{
		if (gameInfoId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			AchievementState result;
			try
			{
				await connection.OpenAsync();
				await EnsureAchievementSchemaAsync(connection);
				Dictionary<AchievementCounterKey, long> counters = new Dictionary<AchievementCounterKey, long>();
				MySqlCommand command = new MySqlCommand("SELECT achievement_type,terms1,terms2,value FROM achievement_counter_v925 WHERE gameinfo_id=@g", connection);
				try
				{
					command.Parameters.AddWithValue("@g", gameInfoId);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					try
					{
						while (await reader.ReadAsync())
						{
							counters[AchievementCounterKey.Of(reader.GetInt32(0), reader.GetString(1), reader.GetString(2))] = reader.GetInt64(3);
						}
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				List<AchievementCompletion> completions = new List<AchievementCompletion>();
				command = new MySqlCommand("SELECT is_sub,achievement_id,completed_at FROM achievement_done_v925 WHERE gameinfo_id=@g", connection);
				try
				{
					command.Parameters.AddWithValue("@g", gameInfoId);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					try
					{
						while (await reader.ReadAsync())
						{
							completions.Add(new AchievementCompletion(reader.GetBoolean(0), reader.GetInt32(1), reader.GetDateTime(2)));
						}
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				ushort title = 0;
				command = new MySqlCommand("SELECT title_id FROM achievement_title_v925 WHERE gameinfo_id=@g", connection);
				try
				{
					command.Parameters.AddWithValue("@g", gameInfoId);
					object obj = await command.ExecuteScalarAsync();
					if (obj != null && !(obj is DBNull))
					{
						title = (ushort)Math.Clamp(Convert.ToInt32(obj), 0, 65535);
					}
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = new AchievementState(counters, completions, title);
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("achievement", "LoadAchievementStateAsync(cuenta={0}): {1}", gameInfoId, ex.Message);
			return null;
		}
	}

	public async Task<bool> SaveAchievementCompletionsAsync(int gameInfoId, IReadOnlyCollection<AchievementCompletion> completions)
	{
		if (gameInfoId <= 0 || completions.Count == 0)
		{
			return true;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				await EnsureAchievementSchemaAsync(connection);
				foreach (AchievementCompletion completion in completions)
				{
					MySqlCommand command = new MySqlCommand("INSERT IGNORE INTO achievement_done_v925(gameinfo_id,is_sub,achievement_id,completed_at) VALUES(@g,@s,@i,@d)", connection);
					try
					{
						command.Parameters.AddWithValue("@g", gameInfoId);
						command.Parameters.AddWithValue("@s", completion.Sub);
						command.Parameters.AddWithValue("@i", completion.Id);
						command.Parameters.AddWithValue("@d", completion.CompletedAt);
						await command.ExecuteNonQueryAsync();
					}
					finally
					{
						if (command != null)
						{
							await command.DisposeAsync();
						}
					}
				}
				result = true;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("achievement", "SaveAchievementCompletionsAsync(cuenta={0}): {1}", gameInfoId, ex.Message);
			return false;
		}
	}

	public async Task<bool> SetAchievementTitleAsync(int gameInfoId, ushort title)
	{
		if (gameInfoId <= 0)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				await EnsureAchievementSchemaAsync(connection);
				MySqlCommand command = new MySqlCommand("INSERT INTO achievement_title_v925(gameinfo_id,title_id) VALUES(@g,@t) ON DUPLICATE KEY UPDATE title_id=VALUES(title_id)", connection);
				bool flag;
				try
				{
					command.Parameters.AddWithValue("@g", gameInfoId);
					command.Parameters.AddWithValue("@t", (int)title);
					await command.ExecuteNonQueryAsync();
					flag = true;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("achievement", "SetAchievementTitleAsync(cuenta={0}): {1}", gameInfoId, ex.Message);
			return false;
		}
	}

	private static async Task EnsurePeriodStartSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "ALTER TABLE useriteminfo ADD COLUMN IF NOT EXISTS periodstart INT NOT NULL DEFAULT 0");
		await Exec(connection, "UPDATE useriteminfo SET periodstart=((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())) WHERE limittime>0 AND periodstart=0");
	}

	public async Task<int> ApplyAutoPermanentAsync(int userId, IReadOnlyDictionary<int, List<int>> itemsByDays)
	{
		if (userId <= 0)
		{
			return -1;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			int result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand start = new MySqlCommand("UPDATE useriteminfo SET periodstart=((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())) WHERE userid=@u AND limittime>0 AND periodstart=0", connection);
				try
				{
					start.Parameters.AddWithValue("@u", userId);
					await start.ExecuteNonQueryAsync();
				}
				finally
				{
					if (start != null)
					{
						await start.DisposeAsync();
					}
				}
				int num = 0;
				foreach (KeyValuePair<int, List<int>> itemsByDay in itemsByDays)
				{
					itemsByDay.Deconstruct(out var key, out var value);
					int days = key;
					List<int> itemIds = value;
					int num2 = num;
					key = await MakePermanentAsync(connection, userId, days, itemIds);
					num = num2 + key;
				}
				if (num > 0)
				{
					Log.Ok("inventory", "auto permanente: {0} objeto(s) del user {1}", num, userId);
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("inventory", "ApplyAutoPermanentAsync({0}): {1}", userId, ex.Message);
			return -1;
		}
	}

	private static async Task<int> MakePermanentAsync(MySqlConnection connection, int userId, int days, IReadOnlyList<int> itemIds)
	{
		if (itemIds.Count == 0 || days <= 0)
		{
			return 0;
		}
		string[] array = new string[itemIds.Count];
		MySqlCommand command = new MySqlCommand
		{
			Connection = connection
		};
		int result;
		try
		{
			for (int i = 0; i < itemIds.Count; i++)
			{
				array[i] = "@i" + i;
				command.Parameters.AddWithValue(array[i], itemIds[i]);
			}
			command.Parameters.AddWithValue("@u", userId);
			command.Parameters.AddWithValue("@need", (long)days * 1440L);
			command.CommandText = "UPDATE useriteminfo SET limittime=0 WHERE userid=@u AND limittime>0 AND periodstart>0 AND periodstart+@need<=limittime AND periodstart+@need<=((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())) AND itemid IN (" + string.Join(",", array) + ")";
			result = await command.ExecuteNonQueryAsync();
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task VerifyCellProgressionRowsAsync(MySqlConnection connection, MySqlTransaction transaction, int gameInfoId, IReadOnlyList<CellProgressionChange> cells)
	{
		foreach (CellProgressionChange cell in cells)
		{
			if (cell.Before.RowId <= 0)
			{
				continue;
			}
			MySqlCommand command = new MySqlCommand("SELECT userid,itemid,level,exp FROM useriteminfo WHERE id=@row FOR UPDATE", connection, transaction);
			try
			{
				command.Parameters.AddWithValue("@row", cell.Before.RowId);
				MySqlDataReader reader = await command.ExecuteReaderAsync();
				try
				{
					if (!(await reader.ReadAsync()) || reader.GetInt32(0) != gameInfoId || reader.GetInt32(1) != cell.Before.ItemId || reader.GetByte(2) != cell.Before.Level || reader.GetInt64(3) != cell.Before.Exp)
					{
						throw new InvalidOperationException("Estado de la cell difiere del banco.");
					}
				}
				finally
				{
					if (reader != null)
					{
						await reader.DisposeAsync();
					}
				}
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
		}
	}

	private static async Task UpdateCellProgressionRowsAsync(MySqlConnection connection, MySqlTransaction transaction, IReadOnlyList<CellProgressionChange> cells)
	{
		foreach (CellProgressionChange cell in cells)
		{
			if (cell.Before.RowId <= 0 || cell.AppliedExp == 0)
			{
				continue;
			}
			MySqlCommand command = new MySqlCommand("UPDATE useriteminfo SET level=@level,exp=@exp WHERE id=@row", connection, transaction);
			try
			{
				command.Parameters.AddWithValue("@level", cell.After.Level);
				command.Parameters.AddWithValue("@exp", cell.After.Exp);
				command.Parameters.AddWithValue("@row", cell.After.RowId);
				if (await command.ExecuteNonQueryAsync() != 1)
				{
					throw new InvalidOperationException("Cell no fue actualizada.");
				}
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
		}
	}

	public async Task<Dictionary<(int Npc, byte Level), long>> LoadCellLevelCurveAsync()
	{
		Dictionary<(int, byte), long> result = new Dictionary<(int, byte), long>();
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT npc,level,exp FROM npcinfo WHERE level BETWEEN 0 AND 255", connection);
				try
				{
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					try
					{
						while (await reader.ReadAsync())
						{
							result[(reader.GetInt32(0), checked((byte)reader.GetInt32(1)))] = reader.GetInt64(2);
						}
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadCellLevelCurveAsync: {0}", ex.Message);
		}
		return result;
	}

	public async Task<bool> UpdateCharacterExperienceAsync(int characterId, uint experience)
	{
		if (characterId <= 0)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("UPDATE characterinfo SET exp = @experience WHERE id = @character", connection);
				bool flag;
				try
				{
					command.Parameters.AddWithValue("@experience", experience);
					command.Parameters.AddWithValue("@character", characterId);
					flag = await command.ExecuteNonQueryAsync() == 1;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("combat", "UpdateCharacterExperienceAsync(character={0}): {1}", characterId, ex.Message);
			return false;
		}
	}

	public async Task<CharacterIdentityLookupResult> FindCharacterIdentityAsync(string characterName)
	{
		_ = 5;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			CharacterIdentityLookupResult result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT g.name,COALESCE(NULLIF(g.buddyname,''),c.name) FROM usergameinfo g JOIN characterinfo c ON c.userid=g.id WHERE c.name=@character LIMIT 1", connection);
				CharacterIdentityLookupResult characterIdentityLookupResult2;
				try
				{
					command.Parameters.AddWithValue("@character", characterName);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					CharacterIdentityLookupResult characterIdentityLookupResult;
					try
					{
						characterIdentityLookupResult = ((await reader.ReadAsync()) ? new CharacterIdentityLookupResult(CharacterIdentityLookupStatus.Success, new CharacterIdentity(reader.GetString(0), reader.GetString(1))) : new CharacterIdentityLookupResult(CharacterIdentityLookupStatus.NotFound));
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
					characterIdentityLookupResult2 = characterIdentityLookupResult;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = characterIdentityLookupResult2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "FindCharacterIdentityAsync('{0}'): {1}", characterName, ex.Message);
			return new CharacterIdentityLookupResult(CharacterIdentityLookupStatus.SystemError);
		}
	}

	private static async Task<PaymentResolution> ResolvePaymentAsync(MySqlConnection connection, MySqlTransaction transaction, PaymentQuoteRequest request)
	{
		if (!request.Payment.UsesCoupon)
		{
			return new PaymentResolution(0, request.BaseCost);
		}
		MySqlCommand itemCommand = new MySqlCommand("SELECT itemid FROM useriteminfo WHERE id=@row AND userid=@u AND characterid=0 LIMIT 1 FOR UPDATE", connection, transaction);
		PaymentResolution result;
		try
		{
			itemCommand.Parameters.AddWithValue("@row", request.Payment.StorageRowId);
			itemCommand.Parameters.AddWithValue("@u", request.UserId);
			object obj = await itemCommand.ExecuteScalarAsync();
			if (obj == null || Convert.ToInt32(obj) != request.Payment.ItemId)
			{
				result = new PaymentResolution(20, 0);
			}
			else if (request.FreePowerUserCard && request.Payment.ItemId == 10000)
			{
				result = new PaymentResolution(0, 0, request.Payment.StorageRowId, request.Payment.ItemId, request.BaseCost);
			}
			else
			{
				int? num = Coupon925Rules.DiscountPercent(request.Payment.ItemId);
				if (num.HasValue)
				{
					int valueOrDefault = num.GetValueOrDefault();
					CharacterEconomyRules.CouponQuote couponQuote = Coupon925Rules.Apply(request.BaseCost, valueOrDefault);
					result = new PaymentResolution(0, couponQuote.FinalCost, request.Payment.StorageRowId, request.Payment.ItemId, couponQuote.LoggedDiscount);
				}
				else
				{
					int itemId = request.Payment.ItemId;
					if ((itemId < 11000 || itemId > 11999) ? true : false)
					{
						result = new PaymentResolution(20, 0);
					}
					else
					{
						MySqlCommand couponCommand = new MySqlCommand("SELECT discount_rate,for_cash FROM couponinfo WHERE id=@item LIMIT 1 FOR UPDATE", connection, transaction);
						PaymentResolution paymentResolution2;
						try
						{
							couponCommand.Parameters.AddWithValue("@item", request.Payment.ItemId);
							MySqlDataReader reader = await couponCommand.ExecuteReaderAsync();
							PaymentResolution paymentResolution;
							try
							{
								if (!(await reader.ReadAsync()))
								{
									paymentResolution = new PaymentResolution(22, 0);
								}
								else
								{
									int discountRate = reader.GetInt32(0);
									bool forCash = reader.GetInt32(1) != 0;
									await reader.DisposeAsync();
									if (forCash != request.PayCash)
									{
										paymentResolution = new PaymentResolution(21, 0);
									}
									else if ((discountRate < 0 || discountRate > 100) ? true : false)
									{
										paymentResolution = new PaymentResolution(22, 0);
									}
									else
									{
										CharacterEconomyRules.CouponQuote couponQuote2 = CharacterEconomyRules.ApplyCoupon(request.BaseCost, discountRate);
										paymentResolution = new PaymentResolution(0, couponQuote2.FinalCost, request.Payment.StorageRowId, request.Payment.ItemId, couponQuote2.LoggedDiscount);
									}
								}
							}
							finally
							{
								if (reader != null)
								{
									await reader.DisposeAsync();
								}
							}
							paymentResolution2 = paymentResolution;
						}
						finally
						{
							if (couponCommand != null)
							{
								await couponCommand.DisposeAsync();
							}
						}
						result = paymentResolution2;
					}
				}
			}
		}
		finally
		{
			if (itemCommand != null)
			{
				await itemCommand.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<long?> ConsumeCouponAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, PaymentResolution payment, int operationItemId)
	{
		if (payment.CouponRowId == 0)
		{
			return null;
		}
		MySqlCommand delete = new MySqlCommand("DELETE FROM useriteminfo WHERE id=@row AND userid=@u AND characterid=0 AND itemid=@item", connection, transaction);
		try
		{
			delete.Parameters.AddWithValue("@row", payment.CouponRowId);
			delete.Parameters.AddWithValue("@u", userId);
			delete.Parameters.AddWithValue("@item", payment.CouponItemId);
			if (await delete.ExecuteNonQueryAsync() != 1)
			{
				throw new InvalidOperationException("Cupom mudou durante a transacao.");
			}
		}
		finally
		{
			if (delete != null)
			{
				await delete.DisposeAsync();
			}
		}
		MySqlCommand log = new MySqlCommand("INSERT INTO logcoupon(coupon_id,item_id,user_id,use_time,discount_amount) VALUES(@coupon,@operation,@u,NOW(),@discount)", connection, transaction);
		long? result;
		try
		{
			log.Parameters.AddWithValue("@coupon", payment.CouponItemId);
			log.Parameters.AddWithValue("@operation", operationItemId);
			log.Parameters.AddWithValue("@u", userId);
			log.Parameters.AddWithValue("@discount", payment.LoggedDiscount);
			await log.ExecuteNonQueryAsync();
			result = log.LastInsertedId;
		}
		finally
		{
			if (log != null)
			{
				await log.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<int[]> GrantRandomPresentAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, byte characterClass, int cashCost, bool couponUsed)
	{
		if (couponUsed)
		{
			return Array.Empty<int>();
		}
		int? itemId = CharacterEconomyRules.RollPresent(cashCost, characterClass);
		if (!itemId.HasValue)
		{
			return Array.Empty<int>();
		}
		MySqlCommand pending = new MySqlCommand("INSERT INTO pendingpresents(present_id,user_id,added_time) VALUES(@item,@u,NOW())", connection, transaction);
		int[] result;
		try
		{
			pending.Parameters.AddWithValue("@item", itemId.Value);
			pending.Parameters.AddWithValue("@u", userId);
			await pending.ExecuteNonQueryAsync();
			long lastInsertedId = pending.LastInsertedId;
			await ExecuteAsync(connection, transaction, "INSERT INTO logpresent(pending_id,present_id,sender_id,user_id,present_time) VALUES(@pending,@item,0,@u,NOW())", ("@pending", lastInsertedId), ("@item", itemId.Value), ("@u", userId));
			result = new int[1] { itemId.Value };
		}
		finally
		{
			if (pending != null)
			{
				await pending.DisposeAsync();
			}
		}
		return result;
	}

	private static Task EnsureLevelPointSchemaAsync(MySqlConnection connection)
	{
		return Exec(connection, "ALTER TABLE characterinfo MODIFY COLUMN levelpoint SMALLINT UNSIGNED NOT NULL DEFAULT 0");
	}

	public async Task<CharacterSelectResult> SelectCharacterAsync(int userId, int characterId)
	{
		_ = 8;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			CharacterSelectResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				CharacterSelectResult characterSelectResult;
				try
				{
					CharacterInfo character = await FindCharacterForSelectionAsync(connection, transaction, userId, characterId);
					if (character == null)
					{
						await transaction.RollbackAsync();
						characterSelectResult = new CharacterSelectResult(CharacterSelectStatus.NotFound);
					}
					else
					{
						MySqlCommand update = new MySqlCommand("UPDATE usergameinfo SET charname=@name WHERE id=@u", connection, transaction);
						CharacterSelectResult characterSelectResult2;
						try
						{
							update.Parameters.AddWithValue("@u", userId);
							update.Parameters.AddWithValue("@name", character.Name);
							await update.ExecuteNonQueryAsync();
							await transaction.CommitAsync();
							character.Used = true;
							characterSelectResult2 = new CharacterSelectResult(CharacterSelectStatus.Success, character);
						}
						finally
						{
							if (update != null)
							{
								await update.DisposeAsync();
							}
						}
						characterSelectResult = characterSelectResult2;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = characterSelectResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "SelectCharacterAsync(user={0}, char={1}): {2}", userId, characterId, ex.Message);
			return new CharacterSelectResult(CharacterSelectStatus.SystemError);
		}
	}

	private static async Task<CharacterInfo?> FindCharacterForSelectionAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int characterId)
	{
		MySqlCommand command = new MySqlCommand("SELECT " + CharSelectColumns + " FROM characterinfo WHERE userid=@u AND id=@id AND auth<>10 LIMIT 1 FOR UPDATE", connection, transaction);
		CharacterInfo result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			command.Parameters.AddWithValue("@id", characterId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			CharacterInfo characterInfo;
			try
			{
				characterInfo = ((await reader.ReadAsync()) ? MapCharacter(reader) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = characterInfo;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	public async Task<CharacterCreateResult> CreateCharacterAsync(int userId, string name, byte charClass, byte slot, int dualistRequiredLevel = 0)
	{
		_ = 16;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			CharacterCreateResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				CharacterCreateResult characterCreateResult;
				try
				{
					if (!(await AccountExistsAsync(connection, transaction, userId)))
					{
						characterCreateResult = await RollbackAsync(transaction, CharacterCreateStatus.Failed);
					}
					else if (await CharacterExistsAsync(connection, transaction, "userid=@u AND auth<>10 AND slot=@slot", userId, slot, name))
					{
						characterCreateResult = await RollbackAsync(transaction, CharacterCreateStatus.SlotOccupied);
					}
					else if (await CharacterExistsAsync(connection, transaction, "name=@name", userId, slot, name))
					{
						characterCreateResult = await RollbackAsync(transaction, CharacterCreateStatus.DuplicateName);
					}
					else
					{
						byte characterClass = charClass;
						if (CharacterLifecycleRules.DualistBlocked(characterClass, dualistRequiredLevel, await HighestCharacterLevelAsync(connection, transaction, userId)))
						{
							characterCreateResult = await RollbackAsync(transaction, CharacterCreateStatus.DualistLevelRequired);
						}
						else
						{
							MySqlCommand insert = new MySqlCommand("INSERT INTO characterinfo(name,userid,class,slot,createtime,changetime) VALUES(@name,@u,@class,@slot,NOW(),NOW())", connection, transaction);
							CharacterCreateResult characterCreateResult3;
							try
							{
								insert.Parameters.AddWithValue("@name", name);
								insert.Parameters.AddWithValue("@u", userId);
								insert.Parameters.AddWithValue("@class", charClass);
								insert.Parameters.AddWithValue("@slot", slot);
								await insert.ExecuteNonQueryAsync();
								int characterId = checked((int)insert.LastInsertedId);
								MySqlCommand activate = new MySqlCommand("UPDATE usergameinfo SET charname=@name WHERE charname='' AND id=@u", connection, transaction);
								CharacterCreateResult characterCreateResult2;
								try
								{
									activate.Parameters.AddWithValue("@name", name);
									activate.Parameters.AddWithValue("@u", userId);
									await activate.ExecuteNonQueryAsync();
									await transaction.CommitAsync();
									characterCreateResult2 = new CharacterCreateResult(CharacterCreateStatus.Success, new CharacterInfo
									{
										Id = characterId,
										UserId = userId,
										Name = name,
										Class = charClass,
										Slot = slot,
										Level = 1
									});
								}
								finally
								{
									if (activate != null)
									{
										await activate.DisposeAsync();
									}
								}
								characterCreateResult3 = characterCreateResult2;
							}
							finally
							{
								if (insert != null)
								{
									await insert.DisposeAsync();
								}
							}
							characterCreateResult = characterCreateResult3;
						}
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = characterCreateResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (MySqlException ex) when (ex.Number == 1062)
		{
			return new CharacterCreateResult(CharacterCreateStatus.DuplicateName);
		}
		catch (Exception ex2)
		{
			Log.Error("db", "CreateCharacterAsync(user={0}, name='{1}', class={2}, slot={3}): {4}", userId, name, charClass, slot, ex2.Message);
			return new CharacterCreateResult(CharacterCreateStatus.Failed);
		}
	}

	private static async Task<int> HighestCharacterLevelAsync(MySqlConnection connection, MySqlTransaction transaction, int userId)
	{
		MySqlCommand command = new MySqlCommand("SELECT COALESCE(MAX(level),0) FROM characterinfo WHERE userid=@u AND auth<>10", connection, transaction);
		int result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			result = Convert.ToInt32(await command.ExecuteScalarAsync());
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<bool> AccountExistsAsync(MySqlConnection connection, MySqlTransaction transaction, int userId)
	{
		MySqlCommand command = new MySqlCommand("SELECT 1 FROM usergameinfo WHERE id=@u LIMIT 1 FOR UPDATE", connection, transaction);
		bool result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			result = await command.ExecuteScalarAsync() != null;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<bool> CharacterExistsAsync(MySqlConnection connection, MySqlTransaction transaction, string predicate, int userId, byte slot, string name)
	{
		MySqlCommand command = new MySqlCommand("SELECT 1 FROM characterinfo WHERE " + predicate + " LIMIT 1 FOR UPDATE", connection, transaction);
		bool result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			command.Parameters.AddWithValue("@slot", slot);
			command.Parameters.AddWithValue("@name", name);
			result = await command.ExecuteScalarAsync() != null;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<CharacterCreateResult> RollbackAsync(MySqlTransaction transaction, CharacterCreateStatus status)
	{
		await transaction.RollbackAsync();
		return new CharacterCreateResult(status);
	}

	public async Task<CharacterStateClearResult> ClearCharacterStateAsync(int userId, string accountId, int characterId, CharacterPayment payment)
	{
		_ = 17;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			CharacterStateClearResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				CharacterStateClearResult characterStateClearResult;
				try
				{
					StateClearData state = await LoadStateClearAsync(connection, transaction, userId, accountId, characterId);
					if (state == null)
					{
						characterStateClearResult = await RollbackStateClearAsync(transaction, CharacterStateClearStatus.Failed);
					}
					else
					{
						int baseCost = CharacterEconomyRules.StateClearCost(state.Level);
						PaymentResolution paymentResult = await ResolvePaymentAsync(connection, transaction, new PaymentQuoteRequest(userId, payment, baseCost, PayCash: true));
						if (paymentResult.FailureStatus != 0)
						{
							characterStateClearResult = await RollbackStateClearAsync(transaction, (CharacterStateClearStatus)paymentResult.FailureStatus);
						}
						else
						{
							int statsTotal = state.StatsTotal;
							if (statsTotal == 0)
							{
								characterStateClearResult = await RollbackStateClearAsync(transaction, CharacterStateClearStatus.NoAllocatedStats);
							}
							else if (state.Cash < paymentResult.Cost)
							{
								characterStateClearResult = await RollbackStateClearAsync(transaction, CharacterStateClearStatus.InsufficientCash);
							}
							else
							{
								int num = statsTotal;
								int val = statsTotal;
								statsTotal = num - Math.Min(val, await ReturnStatBuffSpentAsync(connection, transaction, characterId));
								int baseLevelPoint = Math.Max(0, (state.Level - 1) * 3);
								int totalLevelPoint = state.LevelPoint + statsTotal;
								int returnedPower = Math.Max(0, totalLevelPoint - baseLevelPoint);
								int newPower = state.PowerLevelPoint + returnedPower;
								int newCash = state.Cash - paymentResult.Cost;
								await ExecuteAsync(connection, transaction, "UPDATE characterinfo SET levelpoint=@lp,hit1=0,hit2=0,hit3=0,hit4=0,chit=0,hp=0,ap=0,attackspeed=0,speed=0,maxcp=0 WHERE id=@char AND userid=@u", ("@lp", baseLevelPoint), ("@char", characterId), ("@u", userId));
								await ExecuteAsync(connection, transaction, "UPDATE usergameinfo SET powerlevelpoint=@power WHERE id=@u", ("@power", newPower), ("@u", userId));
								await ExecuteAsync(connection, transaction, SpendableCashUpdateSql("@cash"), ("@cash", newCash), ("@account", accountId));
								long? num2 = await ConsumeCouponAsync(connection, transaction, userId, paymentResult, CharacterEconomyRules.StateClearProduct(state.Level));
								await ExecuteAsync(connection, transaction, "INSERT INTO logcharstateclear(userid,charid,level,cost,cash_prev,cash_cur,totallevelpoint,usedpowerlevelpoint,createtime,coupon_log_id) VALUES(@u,@char,@level,@cost,@prev,@cur,@total,@returned,NOW(),@coupon)", ("@u", userId), ("@char", characterId), ("@level", state.Level), ("@cost", paymentResult.Cost), ("@prev", state.Cash), ("@cur", newCash), ("@total", totalLevelPoint), ("@returned", returnedPower), ("@coupon", num2?.ToString() ?? ""));
								int[] presents = await GrantRandomPresentAsync(connection, transaction, userId, state.Class, paymentResult.Cost, payment.UsesCoupon);
								await transaction.CommitAsync();
								characterStateClearResult = checked(new CharacterStateClearResult(CharacterStateClearStatus.Success, newCash, (ushort)baseLevelPoint, (ushort)newPower, presents));
							}
						}
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = characterStateClearResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "ClearCharacterStateAsync(user={0}, char={1}): {2}", userId, characterId, ex.Message);
			return new CharacterStateClearResult(CharacterStateClearStatus.Failed, 0, 0, 0);
		}
	}

	public async Task<CharacterRenameResult> RenameCharacterAsync(int userId, string accountId, int characterId, string newName, CharacterPayment payment)
	{
		_ = 17;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			CharacterRenameResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				CharacterRenameResult characterRenameResult;
				try
				{
					PaymentResolution paymentResult = await ResolvePaymentAsync(connection, transaction, new PaymentQuoteRequest(userId, payment, 3000, PayCash: true));
					if (paymentResult.FailureStatus != 0)
					{
						characterRenameResult = await RollbackRenameAsync(transaction, (CharacterRenameStatus)paymentResult.FailureStatus);
					}
					else if (await CharacterExistsAsync(connection, transaction, "name=@name", userId, 0, newName))
					{
						characterRenameResult = await RollbackRenameAsync(transaction, CharacterRenameStatus.DuplicateName);
					}
					else
					{
						(string Name, int Cash, byte Class)? current = await LoadRenameAsync(connection, transaction, userId, accountId, characterId);
						if (!current.HasValue)
						{
							characterRenameResult = await RollbackRenameAsync(transaction, CharacterRenameStatus.Failed);
						}
						else if (current.Value.Cash < paymentResult.Cost)
						{
							characterRenameResult = await RollbackRenameAsync(transaction, CharacterRenameStatus.InsufficientCash);
						}
						else
						{
							int newCash = current.Value.Cash - paymentResult.Cost;
							await ExecuteAsync(connection, transaction, "UPDATE characterinfo SET name=@name WHERE id=@char AND userid=@u", ("@name", newName), ("@char", characterId), ("@u", userId));
							await ExecuteAsync(connection, transaction, SpendableCashUpdateSql("@cash"), ("@cash", newCash), ("@account", accountId));
							await ExecuteAsync(connection, transaction, "UPDATE usergameinfo SET charname=@name WHERE id=@u AND charname=@old", ("@name", newName), ("@u", userId), ("@old", current.Value.Name));
							long? num = await ConsumeCouponAsync(connection, transaction, userId, paymentResult, 10005);
							await ExecuteAsync(connection, transaction, "INSERT INTO logchangecharname(userid,charid,cost,cash_prev,cash_cur,charname_prev,createtime,coupon_log_id) VALUES(@u,@char,@cost,@prev,@cur,@old,NOW(),@coupon)", ("@u", userId), ("@char", characterId), ("@cost", paymentResult.Cost), ("@prev", current.Value.Cash), ("@cur", newCash), ("@old", current.Value.Name), ("@coupon", num?.ToString() ?? ""));
							int[] presents = await GrantRandomPresentAsync(connection, transaction, userId, current.Value.Class, paymentResult.Cost, payment.UsesCoupon);
							await transaction.CommitAsync();
							characterRenameResult = new CharacterRenameResult(CharacterRenameStatus.Success, newCash, newName, presents);
						}
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = characterRenameResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (MySqlException ex) when (ex.Number == 1062)
		{
			return new CharacterRenameResult(CharacterRenameStatus.DuplicateName);
		}
		catch (Exception ex2)
		{
			Log.Error("db", "RenameCharacterAsync(user={0}, char={1}, name='{2}'): {3}", userId, characterId, newName, ex2.Message);
			return new CharacterRenameResult(CharacterRenameStatus.Failed);
		}
	}

	public async Task<CharacterRenameStatus> RenameCharacterWithItemAsync(int userId, int characterId, StorageItem item, string newName)
	{
		if (userId <= 0 || characterId <= 0 || item.Id <= 0)
		{
			return CharacterRenameStatus.Failed;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			CharacterRenameStatus result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				CharacterRenameStatus characterRenameStatus;
				try
				{
					if (!(await AllLiveAsync(connection, transaction, userId, item)))
					{
						characterRenameStatus = await RollbackRenameStatusAsync(transaction, CharacterRenameStatus.InvalidCouponItem);
					}
					else if (await CharacterExistsAsync(connection, transaction, "name=@name", userId, 0, newName))
					{
						characterRenameStatus = await RollbackRenameStatusAsync(transaction, CharacterRenameStatus.DuplicateName);
					}
					else
					{
						MySqlCommand command = new MySqlCommand("SELECT name FROM characterinfo WHERE id=@char AND userid=@u", connection, transaction);
						string old;
						try
						{
							command.Parameters.AddWithValue("@char", characterId);
							command.Parameters.AddWithValue("@u", userId);
							old = (await command.ExecuteScalarAsync()) as string;
						}
						finally
						{
							if (command != null)
							{
								await command.DisposeAsync();
							}
						}
						if (old == null)
						{
							characterRenameStatus = await RollbackRenameStatusAsync(transaction, CharacterRenameStatus.Failed);
						}
						else
						{
							await DeleteInventoryItemAsync(connection, transaction, item.Id, userId);
							await ExecuteAsync(connection, transaction, "UPDATE characterinfo SET name=@name WHERE id=@char AND userid=@u", ("@name", newName), ("@char", characterId), ("@u", userId));
							await ExecuteAsync(connection, transaction, "UPDATE usergameinfo SET charname=@name WHERE id=@u AND charname=@old", ("@name", newName), ("@u", userId), ("@old", old));
							await ExecuteAsync(connection, transaction, "INSERT INTO logchangecharname(userid,charid,cost,cash_prev,cash_cur,charname_prev,createtime,coupon_log_id) VALUES(@u,@char,0,0,0,@old,NOW(),@coupon)", ("@u", userId), ("@char", characterId), ("@old", old), ("@coupon", ""));
							await transaction.CommitAsync();
							characterRenameStatus = CharacterRenameStatus.Success;
						}
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = characterRenameStatus;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (MySqlException ex) when (ex.Number == 1062)
		{
			return CharacterRenameStatus.DuplicateName;
		}
		catch (Exception ex2)
		{
			Log.Error("db", "RenameCharacterWithItemAsync(user={0}, char={1}, name='{2}'): {3}", userId, characterId, newName, ex2.Message);
			return CharacterRenameStatus.Failed;
		}
	}

	private static async Task<CharacterRenameStatus> RollbackRenameStatusAsync(MySqlTransaction transaction, CharacterRenameStatus status)
	{
		await transaction.RollbackAsync();
		return status;
	}

	private static async Task<StateClearData?> LoadStateClearAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, string accountId, int characterId)
	{
		MySqlCommand command = new MySqlCommand("SELECT c.level,c.class,c.levelpoint,c.hit1+c.hit2+c.hit3+c.hit4+c.chit+c.hp+c.ap+c.attackspeed+c.speed+c.maxcp,g.powerlevelpoint,(ca.cash+ca.rcash) FROM characterinfo c JOIN usergameinfo g ON g.id=c.userid JOIN cash ca ON ca.id=@account WHERE c.id=@char AND c.userid=@u LIMIT 1 FOR UPDATE", connection, transaction);
		StateClearData result;
		try
		{
			command.Parameters.AddWithValue("@account", accountId);
			command.Parameters.AddWithValue("@char", characterId);
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			StateClearData stateClearData;
			try
			{
				stateClearData = ((await reader.ReadAsync()) ? new StateClearData(reader.GetInt32(0), reader.GetByte(1), reader.GetInt32(2), reader.GetInt32(3), reader.GetInt32(4), reader.GetInt32(5)) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = stateClearData;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<(string Name, int Cash, byte Class)?> LoadRenameAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, string accountId, int characterId)
	{
		MySqlCommand command = new MySqlCommand("SELECT c.name,(ca.cash+ca.rcash),c.class FROM characterinfo c JOIN cash ca ON ca.id=@account WHERE c.id=@char AND c.userid=@u LIMIT 1 FOR UPDATE", connection, transaction);
		(string Name, int Cash, byte Class)? result;
		try
		{
			command.Parameters.AddWithValue("@account", accountId);
			command.Parameters.AddWithValue("@char", characterId);
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			(string Name, int Cash, byte Class)? tuple;
			try
			{
				tuple = ((await reader.ReadAsync()) ? new(string, int, byte)?((reader.GetString(0), reader.GetInt32(1), reader.GetByte(2))) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = tuple;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task ExecuteAsync(MySqlConnection connection, MySqlTransaction transaction, string sql, params (string Name, object Value)[] parameters)
	{
		MySqlCommand command = new MySqlCommand(sql, connection, transaction);
		try
		{
			for (int i = 0; i < parameters.Length; i++)
			{
				(string, object) tuple = parameters[i];
				command.Parameters.AddWithValue(tuple.Item1, tuple.Item2);
			}
			await command.ExecuteNonQueryAsync();
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private static async Task<CharacterStateClearResult> RollbackStateClearAsync(MySqlTransaction transaction, CharacterStateClearStatus status)
	{
		await transaction.RollbackAsync();
		return new CharacterStateClearResult(status, 0, 0, 0);
	}

	private static async Task<CharacterRenameResult> RollbackRenameAsync(MySqlTransaction transaction, CharacterRenameStatus status)
	{
		await transaction.RollbackAsync();
		return new CharacterRenameResult(status);
	}

	public async Task<ChatPersistenceState> LoadChatStateAsync(string accountId)
	{
		_ = 3;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ChatPersistenceState result;
			try
			{
				await connection.OpenAsync();
				result = new ChatPersistenceState(await ReadMuteAsync(connection, accountId), await ReadBlocksAsync(connection, accountId));
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("chat", "error al cargar moderación de '{0}': {1}", accountId, ex.Message);
			return new ChatPersistenceState(DateTime.MinValue, Array.Empty<string>());
		}
	}

	private static async Task<DateTime> ReadMuteAsync(MySqlConnection connection, string accountId)
	{
		MySqlCommand command = new MySqlCommand("SELECT muted_until FROM chat_mute WHERE account_id=@account AND muted_until>UTC_TIMESTAMP(6)", connection);
		DateTime result;
		try
		{
			command.Parameters.AddWithValue("@account", accountId);
			object obj = await command.ExecuteScalarAsync();
			result = ((obj == null) ? DateTime.MinValue : DateTime.SpecifyKind(Convert.ToDateTime(obj), DateTimeKind.Utc));
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<IReadOnlyList<string>> ReadBlocksAsync(MySqlConnection connection, string accountId)
	{
		MySqlCommand command = new MySqlCommand("SELECT blocked_account_id FROM chat_block WHERE owner_account_id=@account", connection);
		IReadOnlyList<string> result;
		try
		{
			command.Parameters.AddWithValue("@account", accountId);
			List<string> blocked = new List<string>();
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			IReadOnlyList<string> readOnlyList;
			try
			{
				while (await reader.ReadAsync())
				{
					blocked.Add(reader.GetString(0));
				}
				readOnlyList = blocked;
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = readOnlyList;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	public async Task SaveAutomaticMuteAsync(string accountId, DateTime mutedUntilUtc, string reason)
	{
		_ = 3;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("INSERT INTO chat_mute(account_id,muted_until,reason,operator_id,updated_at) VALUES(@account,@until,@reason,'automatic',UTC_TIMESTAMP(6)) ON DUPLICATE KEY UPDATE muted_until=GREATEST(muted_until,@until),reason=@reason,operator_id='automatic',updated_at=UTC_TIMESTAMP(6)", connection);
				try
				{
					command.Parameters.AddWithValue("@account", accountId);
					command.Parameters.AddWithValue("@until", mutedUntilUtc);
					command.Parameters.AddWithValue("@reason", reason);
					await command.ExecuteNonQueryAsync();
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("chat", "error al guardar mute de '{0}': {1}", accountId, ex.Message);
		}
	}

	public async Task AuditChatDecisionAsync(string sender, string target, ChatScope scope, ChatModerationDecision decision, int originalLength)
	{
		if (decision.Action == ChatModerationAction.Allowed)
		{
			return;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("INSERT INTO chat_moderation_log(sender_account,target_account,scope,action,rule,original_length,result_length,content_sha256,created_at) VALUES(@sender,@target,@scope,@action,@rule,@before,@after,@hash,UTC_TIMESTAMP(6))", connection);
				try
				{
					command.Parameters.AddWithValue("@sender", sender);
					command.Parameters.AddWithValue("@target", target);
					command.Parameters.AddWithValue("@scope", (byte)scope);
					command.Parameters.AddWithValue("@action", (byte)decision.Action);
					command.Parameters.AddWithValue("@rule", decision.Rule);
					command.Parameters.AddWithValue("@hash", HashText(decision.Text));
					command.Parameters.AddWithValue("@before", originalLength);
					command.Parameters.AddWithValue("@after", decision.Text.Length);
					await command.ExecuteNonQueryAsync();
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("chat", "error en la auditoría sender='{0}': {1}", sender, ex.Message);
		}
	}

	private static string HashText(string text)
	{
		return Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text)));
	}

	public Task<bool> PostChristmasGiftAsync(int userId, int itemId)
	{
		return PostPresentAsync(userId, itemId, "event");
	}

	public async Task<bool> PostPresentAsync(int userId, int itemId, string area)
	{
		if (userId <= 0 || itemId <= 0)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool flag;
				try
				{
					await InsertPackagePresentAsync(connection, transaction, userId, itemId);
					await transaction.CommitAsync();
					flag = true;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error(area, "PostPresentAsync(user={0}, item={1}): {2}", userId, itemId, ex.Message);
			return false;
		}
	}

	public async Task<ClanLoginSnapshot> LoadClanLoginSnapshotAsync(int gameInfoId, int clanId)
	{
		if (clanId <= 0)
		{
			return ClanLoginSnapshot.Empty;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ClanLoginSnapshot result;
			try
			{
				await connection.OpenAsync();
				ClanLoginSnapshot snapshot = await LoadClanHeaderAsync(connection, gameInfoId, clanId);
				if (snapshot == null)
				{
					result = ClanLoginSnapshot.Empty;
				}
				else
				{
					string upperCharacter = await LoadTreeUpperCharacterAsync(connection, snapshot.TreeUpperAccount);
					MySqlConnection connection2 = connection;
					IReadOnlyList<ClanTreeChild> children = await LoadTreeChildrenAsync(connection2, await LoadAccountNameAsync(connection, gameInfoId));
					result = snapshot with
					{
						TreeUpperCharacter = upperCharacter,
						Children = children
					};
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("clan", "LoadClanLoginSnapshotAsync(game={0}, clan={1}): {2}", gameInfoId, clanId, ex.Message);
			return ClanLoginSnapshot.Empty;
		}
	}

	private static async Task<ClanLoginSnapshot?> LoadClanHeaderAsync(MySqlConnection connection, int gameInfoId, int clanId)
	{
		MySqlCommand command = new MySqlCommand("SELECT c.id,COALESCE(c.name,''),(SELECT COUNT(*)+1 FROM claninfo r WHERE r.exp>c.exp OR (r.exp=c.exp AND r.id<c.id)),(SELECT COUNT(*) FROM usergameinfo x WHERE x.clanid=c.id),COALESCE(c.point,0),g.clanpoint,g.clanrank,COALESCE((SELECT m.charname FROM usergameinfo m WHERE m.id=c.masterid ORDER BY m.name LIMIT 1),''),g.treeuppername,g.treerank,COALESCE(g.clangrade,0),c.win,c.lose,c.draw,c.exp,c.emblem_bg,c.emblem_ribbon,c.emblem_pattern FROM usergameinfo g JOIN claninfo c ON c.id=g.clanid WHERE g.id=@game AND g.clanid=@clan LIMIT 1", connection);
		checked
		{
			ClanLoginSnapshot result;
			try
			{
				command.Parameters.AddWithValue("@game", gameInfoId);
				command.Parameters.AddWithValue("@clan", clanId);
				MySqlDataReader reader = await command.ExecuteReaderAsync();
				ClanLoginSnapshot clanLoginSnapshot;
				try
				{
					clanLoginSnapshot = ((await reader.ReadAsync()) ? new ClanLoginSnapshot
					{
						Id = reader.GetInt32(0),
						Grade = (byte)reader.GetInt32(10),
						Name = reader.GetString(1),
						Rank = (uint)reader.GetInt64(2),
						Members = (ushort)reader.GetInt32(3),
						Point = (uint)reader.GetInt64(4),
						MemberPoint = (uint)reader.GetInt64(5),
						MemberRank = (uint)reader.GetInt64(6),
						MasterCharacterName = reader.GetString(7),
						TreeUpperAccount = reader.GetString(8),
						TreeRank = (byte)reader.GetInt32(9),
						Win = unchecked((uint)Math.Max(0, reader.GetInt32(11))),
						Lose = unchecked((uint)Math.Max(0, reader.GetInt32(12))),
						Draw = unchecked((uint)Math.Max(0, reader.GetInt32(13))),
						Exp = unchecked((uint)Math.Max(0, reader.GetInt32(14))),
						Emblem = new ClanEmblem(reader.GetByte(15), reader.GetByte(16), reader.GetByte(17))
					} : null);
				}
				finally
				{
					if (reader != null)
					{
						await reader.DisposeAsync();
					}
				}
				result = clanLoginSnapshot;
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
			return result;
		}
	}

	private static async Task<string> LoadAccountNameAsync(MySqlConnection connection, int gameInfoId)
	{
		MySqlCommand command = new MySqlCommand("SELECT name FROM usergameinfo WHERE id=@game ORDER BY name LIMIT 1", connection);
		string result;
		try
		{
			command.Parameters.AddWithValue("@game", gameInfoId);
			result = ((await command.ExecuteScalarAsync()) as string) ?? "";
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<string> LoadTreeUpperCharacterAsync(MySqlConnection connection, string upperAccount)
	{
		if (upperAccount.Length == 0)
		{
			return "";
		}
		MySqlCommand command = new MySqlCommand("SELECT charname FROM usergameinfo WHERE name=@name LIMIT 1", connection);
		string result;
		try
		{
			command.Parameters.AddWithValue("@name", upperAccount);
			result = ((await command.ExecuteScalarAsync()) as string) ?? "";
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<IReadOnlyList<ClanTreeChild>> LoadTreeChildrenAsync(MySqlConnection connection, string accountName)
	{
		List<ClanTreeChild> children = new List<ClanTreeChild>();
		if (accountName.Length == 0)
		{
			return children;
		}
		MySqlCommand command = new MySqlCommand("SELECT name,charname FROM usergameinfo WHERE treeuppername=@owner ORDER BY id LIMIT 7", connection);
		IReadOnlyList<ClanTreeChild> result;
		try
		{
			command.Parameters.AddWithValue("@owner", accountName);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			IReadOnlyList<ClanTreeChild> readOnlyList;
			try
			{
				while (await reader.ReadAsync())
				{
					children.Add(new ClanTreeChild(reader.GetString(0), reader.GetString(1)));
				}
				readOnlyList = children;
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = readOnlyList;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task EnsureClanSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "ALTER TABLE claninfo ADD COLUMN IF NOT EXISTS emblem_bg TINYINT UNSIGNED NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS emblem_ribbon TINYINT UNSIGNED NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS emblem_pattern TINYINT UNSIGNED NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS win INT NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS lose INT NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS draw INT NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS exp INT NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS notice VARCHAR(200) NOT NULL DEFAULT '',ADD COLUMN IF NOT EXISTS intro VARCHAR(200) NOT NULL DEFAULT ''");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS clanrequest (id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,clanid INT NOT NULL,userid INT NOT NULL,created DATETIME NOT NULL,UNIQUE KEY ux_clanrequest_user (userid),INDEX ix_clanrequest_clan (clanid)) ENGINE=InnoDB");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS clanactivity (id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,clanid INT NOT NULL,name VARCHAR(12) NOT NULL,type TINYINT NOT NULL,created DATETIME NOT NULL,INDEX ix_clanactivity_clan (clanid,id)) ENGINE=InnoDB");
	}

	private static ClanSheet ReadSheet(MySqlDataReader reader)
	{
		return new ClanSheet(reader.GetInt32(0), reader.GetString(1), reader.GetString(2), reader.GetInt32(3), (uint)reader.GetInt64(4), (uint)Math.Max(0, reader.GetInt32(5)), (uint)Math.Max(0, reader.GetInt32(6)), (uint)Math.Max(0, reader.GetInt32(7)), (uint)Math.Max(0, reader.GetInt32(8)), new ClanEmblem(reader.GetByte(9), reader.GetByte(10), reader.GetByte(11)), reader.GetString(12), reader.GetString(13), (uint)Math.Max(0L, reader.GetInt64(14)));
	}

	public Task<ClanSheet?> LoadClanSheetAsync(int clanId)
	{
		return QueryClanAsync(clanId, "LoadClanSheetAsync", async delegate(MySqlConnection connection)
		{
			MySqlCommand command = new MySqlCommand("SELECT c.id,COALESCE(c.name,''),COALESCE(m.charname,''),(SELECT COUNT(*) FROM usergameinfo x WHERE x.clanid=c.id),(SELECT COUNT(*)+1 FROM claninfo r WHERE r.exp>c.exp OR (r.exp=c.exp AND r.id<c.id)),c.win,c.lose,c.draw,c.exp,c.emblem_bg,c.emblem_ribbon,c.emblem_pattern,c.notice,c.intro,COALESCE(c.point,0) FROM claninfo c LEFT JOIN usergameinfo m ON m.id=c.masterid WHERE c.id=@clan", connection);
			ClanSheet result;
			try
			{
				command.Parameters.AddWithValue("@clan", clanId);
				MySqlDataReader reader = await command.ExecuteReaderAsync();
				ClanSheet clanSheet;
				try
				{
					clanSheet = ((await reader.ReadAsync()) ? ReadSheet(reader) : null);
				}
				finally
				{
					if (reader != null)
					{
						await reader.DisposeAsync();
					}
				}
				result = clanSheet;
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
			return result;
		});
	}

	public Task<ClanSheet?> FindClanSheetAsync(string name)
	{
		string name2 = name;
		return QueryClanAsync(0, "FindClanSheetAsync", async delegate(MySqlConnection connection)
		{
			MySqlCommand command = new MySqlCommand("SELECT c.id,COALESCE(c.name,''),COALESCE(m.charname,''),(SELECT COUNT(*) FROM usergameinfo x WHERE x.clanid=c.id),(SELECT COUNT(*)+1 FROM claninfo r WHERE r.exp>c.exp OR (r.exp=c.exp AND r.id<c.id)),c.win,c.lose,c.draw,c.exp,c.emblem_bg,c.emblem_ribbon,c.emblem_pattern,c.notice,c.intro,COALESCE(c.point,0) FROM claninfo c LEFT JOIN usergameinfo m ON m.id=c.masterid WHERE c.name=@name LIMIT 1", connection);
			ClanSheet result;
			try
			{
				command.Parameters.AddWithValue("@name", name2);
				MySqlDataReader reader = await command.ExecuteReaderAsync();
				ClanSheet clanSheet;
				try
				{
					clanSheet = ((await reader.ReadAsync()) ? ReadSheet(reader) : null);
				}
				finally
				{
					if (reader != null)
					{
						await reader.DisposeAsync();
					}
				}
				result = clanSheet;
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
			return result;
		});
	}

	public async Task<IReadOnlyList<ClanMember>?> LoadClanRosterAsync(int clanId)
	{
		return await QueryClanAsync(clanId, "LoadClanRosterAsync", async delegate(MySqlConnection connection)
		{
			MySqlCommand command = new MySqlCommand("SELECT id,LEFT(name,16),LEFT(charname,12),clangrade FROM usergameinfo WHERE clanid=@clan ORDER BY clangrade DESC,id LIMIT 99", connection);
			IReadOnlyList<ClanMember> result;
			try
			{
				command.Parameters.AddWithValue("@clan", clanId);
				MySqlDataReader reader = await command.ExecuteReaderAsync();
				IReadOnlyList<ClanMember> readOnlyList;
				try
				{
					List<ClanMember> members = new List<ClanMember>();
					while (await reader.ReadAsync())
					{
						members.Add(new ClanMember(reader.GetInt32(0), reader.GetString(1), reader.GetString(2), (byte)Math.Clamp(reader.GetInt32(3), 0, 4)));
					}
					readOnlyList = members;
				}
				finally
				{
					if (reader != null)
					{
						await reader.DisposeAsync();
					}
				}
				result = readOnlyList;
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
			return result;
		});
	}

	public async Task<bool> ClanNameExistsAsync(string name)
	{
		string name2 = name;
		return (await QueryClanAsync(0, "ClanNameExistsAsync", async delegate(MySqlConnection connection)
		{
			MySqlCommand command = new MySqlCommand("SELECT 1 FROM claninfo WHERE name=@name LIMIT 1", connection);
			bool? result;
			try
			{
				command.Parameters.AddWithValue("@name", name2);
				result = await command.ExecuteScalarAsync() != null;
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
			return result;
		})).GetValueOrDefault(true);
	}

	public async Task<int?> CreateClanAsync(int userId, string name, ClanEmblem emblem, StorageItem item)
	{
		_ = 13;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			int? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				int? num;
				try
				{
					bool flag = !(await AllLiveAsync(connection, transaction, userId, item));
					if (!flag)
					{
						flag = await ScalarAsync(connection, transaction, "SELECT clanid FROM usergameinfo WHERE id=@u", ("@u", userId)) != 0;
					}
					bool flag2 = flag;
					if (!flag2)
					{
						flag2 = await ScalarAsync(connection, transaction, "SELECT COUNT(*) FROM claninfo WHERE name=@n", ("@n", name)) != 0;
					}
					if (flag2)
					{
						await transaction.RollbackAsync();
						num = 0;
					}
					else
					{
						MySqlCommand insert = new MySqlCommand("INSERT INTO claninfo(masterid,mastername,name,point,members,rank,createtime,country,emblem_bg,emblem_ribbon,emblem_pattern) SELECT id,LEFT(name,16),@n,0,1,0,NOW(),0,@bg,@rb,@pt FROM usergameinfo WHERE id=@u", connection, transaction);
						int? num2;
						try
						{
							insert.Parameters.AddWithValue("@n", name);
							insert.Parameters.AddWithValue("@bg", emblem.Background);
							insert.Parameters.AddWithValue("@rb", emblem.Ribbon);
							insert.Parameters.AddWithValue("@pt", emblem.Pattern);
							insert.Parameters.AddWithValue("@u", userId);
							await insert.ExecuteNonQueryAsync();
							int clanId = checked((int)insert.LastInsertedId);
							await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET clanid=@c,clangrade=4 WHERE id=@u", ("@c", clanId), ("@u", userId));
							await ExecuteCountAsync(connection, transaction, "DELETE FROM clanrequest WHERE userid=@u", ("@u", userId));
							await DeleteInventoryItemAsync(connection, transaction, item.Id, userId);
							await transaction.CommitAsync();
							Log.Ok("clan", "creado: clan {0} '{1}' maestro user={2} (objeto fila {3})", clanId, name, userId, item.Id);
							num2 = clanId;
						}
						finally
						{
							if (insert != null)
							{
								await insert.DisposeAsync();
							}
						}
						num = num2;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("clan", "CreateClanAsync(user={0}, '{1}'): {2}", userId, name, ex.Message);
			return null;
		}
	}

	public async Task<bool?> UpdateClanByMasterAsync(int userId, int clanId, StorageItem item, string? newName, ClanEmblem? emblem)
	{
		_ = 11;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool? flag4;
				try
				{
					bool flag = await AllLiveAsync(connection, transaction, userId, item);
					if (flag)
					{
						flag = await ScalarAsync(connection, transaction, "SELECT COUNT(*) FROM usergameinfo WHERE id=@u AND clanid=@c AND clangrade=4", ("@u", userId), ("@c", clanId)) == 1;
					}
					bool flag2 = flag;
					if (flag2)
					{
						bool flag3 = newName == null;
						if (!flag3)
						{
							flag3 = await ScalarAsync(connection, transaction, "SELECT COUNT(*) FROM claninfo WHERE name=@n", ("@n", newName)) == 0;
						}
						flag2 = flag3;
					}
					if (!flag2)
					{
						await transaction.RollbackAsync();
						flag4 = false;
					}
					else
					{
						if (newName != null)
						{
							await ExecuteCountAsync(connection, transaction, "UPDATE claninfo SET name=@n WHERE id=@c", ("@n", newName), ("@c", clanId));
						}
						if (emblem.HasValue)
						{
							ClanEmblem valueOrDefault = emblem.GetValueOrDefault();
							await ExecuteCountAsync(connection, transaction, "UPDATE claninfo SET emblem_bg=@bg,emblem_ribbon=@rb,emblem_pattern=@pt WHERE id=@c", ("@bg", valueOrDefault.Background), ("@rb", valueOrDefault.Ribbon), ("@pt", valueOrDefault.Pattern), ("@c", clanId));
						}
						await DeleteInventoryItemAsync(connection, transaction, item.Id, userId);
						await transaction.CommitAsync();
						Log.Ok("clan", "clan {0}: {1} por user={2}", clanId, (newName != null) ? ("nombre '" + newName + "'") : "emblema", userId);
						flag4 = true;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag4;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("clan", "UpdateClanByMasterAsync(user={0}, clan={1}): {2}", userId, clanId, ex.Message);
			return null;
		}
	}

	public async Task<bool> LeaveClanAsync(int userId, int clanId, bool disband)
	{
		return await RunClanTransactionAsync("LeaveClanAsync", async delegate(MySqlConnection connection, MySqlTransaction transaction)
		{
			if (disband)
			{
				await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET clanid=0,clangrade=0 WHERE clanid=@c", ("@c", clanId));
				await ExecuteCountAsync(connection, transaction, "DELETE FROM clanrequest WHERE clanid=@c", ("@c", clanId));
				await ExecuteCountAsync(connection, transaction, "DELETE FROM clanactivity WHERE clanid=@c", ("@c", clanId));
				return await ExecuteCountAsync(connection, transaction, "DELETE FROM claninfo WHERE id=@c AND masterid=@u", ("@c", clanId), ("@u", userId)) == 1;
			}
			return await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET clanid=0,clangrade=0 WHERE id=@u AND clanid=@c AND clangrade<>4", ("@u", userId), ("@c", clanId)) == 1;
		});
	}

	public async Task<bool> SetMemberGradeAsync(int clanId, int actorId, int targetId, byte grade)
	{
		return await RunClanTransactionAsync("SetMemberGradeAsync", async delegate(MySqlConnection connection, MySqlTransaction transaction)
		{
			if (grade == 0)
			{
				return await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET clanid=0,clangrade=0 WHERE id=@t AND clanid=@c AND clangrade<>4", ("@t", targetId), ("@c", clanId)) == 1;
			}
			if (await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET clangrade=@g WHERE id=@t AND clanid=@c", ("@g", grade), ("@t", targetId), ("@c", clanId)) != 1)
			{
				return false;
			}
			if (grade == 4)
			{
				await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET clangrade=2 WHERE id=@a AND clanid=@c", ("@a", actorId), ("@c", clanId));
				await ExecuteCountAsync(connection, transaction, "UPDATE claninfo SET masterid=@t,mastername=(SELECT LEFT(name,16) FROM usergameinfo WHERE id=@t) WHERE id=@c", ("@t", targetId), ("@c", clanId));
			}
			return true;
		});
	}

	public async Task<byte> ApplyToClanAsync(int userId, string clanName, bool replace)
	{
		_ = 10;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			byte result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				byte b4;
				try
				{
					int clanId = await ScalarAsync(connection, transaction, "SELECT id FROM claninfo WHERE name=@n", ("@n", clanName));
					byte b;
					if (clanId == 0)
					{
						b = 3;
					}
					else
					{
						byte b2;
						if (await ScalarAsync(connection, transaction, "SELECT clanid FROM usergameinfo WHERE id=@u", ("@u", userId)) != 0)
						{
							b2 = 4;
						}
						else
						{
							bool flag = !replace;
							if (flag)
							{
								flag = await ScalarAsync(connection, transaction, "SELECT COUNT(*) FROM clanrequest WHERE userid=@u", ("@u", userId)) != 0;
							}
							byte b3 = (byte)(flag ? 1 : ((await ScalarAsync(connection, transaction, "SELECT COUNT(*) FROM clanrequest WHERE clanid=@c AND userid<>@u", ("@c", clanId), ("@u", userId)) >= 20) ? 2 : 0));
							b2 = b3;
						}
						b = b2;
					}
					byte status = b;
					if (status != 0)
					{
						await transaction.RollbackAsync();
						b4 = status;
					}
					else
					{
						await ExecuteCountAsync(connection, transaction, "REPLACE INTO clanrequest(clanid,userid,created) VALUES(@c,@u,NOW())", ("@c", clanId), ("@u", userId));
						await transaction.CommitAsync();
						Log.Ok("clan", "solicitud: user={0} -> clan {1} '{2}'", userId, clanId, clanName);
						b4 = 0;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = b4;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("clan", "ApplyToClanAsync(user={0}, '{1}'): {2}", userId, clanName, ex.Message);
			return 4;
		}
	}

	public async Task<IReadOnlyList<ClanApplicant>?> LoadClanRequestsAsync(int clanId)
	{
		return await QueryClanAsync(clanId, "LoadClanRequestsAsync", async delegate(MySqlConnection connection)
		{
			MySqlCommand command = new MySqlCommand("SELECT g.id,LEFT(g.charname,12),COALESCE(ch.class,0),COALESCE(ch.level,1) FROM clanrequest r JOIN usergameinfo g ON g.id=r.userid LEFT JOIN characterinfo ch ON ch.userid=g.id AND ch.name=g.charname AND ch.auth<>10 WHERE r.clanid=@c ORDER BY r.id LIMIT 20", connection);
			IReadOnlyList<ClanApplicant> result;
			try
			{
				command.Parameters.AddWithValue("@c", clanId);
				MySqlDataReader reader = await command.ExecuteReaderAsync();
				IReadOnlyList<ClanApplicant> readOnlyList;
				try
				{
					List<ClanApplicant> list = new List<ClanApplicant>();
					while (await reader.ReadAsync())
					{
						list.Add(new ClanApplicant(reader.GetInt32(0), reader.GetString(1), (byte)Math.Clamp(reader.GetInt32(2), 0, 5), (byte)Math.Clamp(reader.GetInt32(3), 1, 99)));
					}
					readOnlyList = list;
				}
				finally
				{
					if (reader != null)
					{
						await reader.DisposeAsync();
					}
				}
				result = readOnlyList;
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
			return result;
		});
	}

	public async Task<bool> DecideClanRequestAsync(int clanId, int applicantId, bool approve, int maxMembers = 99)
	{
		return await RunClanTransactionAsync("DecideClanRequestAsync", async delegate(MySqlConnection connection, MySqlTransaction transaction)
		{
			if (await ExecuteCountAsync(connection, transaction, "DELETE FROM clanrequest WHERE clanid=@c AND userid=@u", ("@c", clanId), ("@u", applicantId)) != 1)
			{
				return false;
			}
			if (!approve)
			{
				return true;
			}
			return await ScalarAsync(connection, transaction, "SELECT COUNT(*) FROM usergameinfo WHERE clanid=@c", ("@c", clanId)) < Math.Clamp(maxMembers, 1, 99) && await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET clanid=@c,clangrade=2 WHERE id=@u AND clanid=0", ("@c", clanId), ("@u", applicantId)) == 1;
		});
	}

	public async Task<bool> SetClanTextAsync(int clanId, bool intro, string text)
	{
		string text2 = text;
		return await RunClanTransactionAsync("SetClanTextAsync", async (MySqlConnection connection, MySqlTransaction transaction) => await ExecuteCountAsync(connection, transaction, intro ? "UPDATE claninfo SET intro=@t WHERE id=@c" : "UPDATE claninfo SET notice=@t WHERE id=@c", ("@t", text2), ("@c", clanId)) == 1);
	}

	public async Task RecordClanActivityAsync(int clanId, string name, byte type)
	{
		string name2 = name;
		await RunClanTransactionAsync("RecordClanActivityAsync", async (MySqlConnection connection, MySqlTransaction transaction) => await ExecuteCountAsync(connection, transaction, "INSERT INTO clanactivity(clanid,name,type,created) VALUES(@c,@n,@t,NOW())", ("@c", clanId), ("@n", name2), ("@t", type)) == 1);
	}

	public async Task<IReadOnlyList<ClanActivity>> LoadClanActivityAsync(int clanId)
	{
		return (await QueryClanAsync(clanId, "LoadClanActivityAsync", async delegate(MySqlConnection connection)
		{
			MySqlCommand command = new MySqlCommand("SELECT name,type FROM clanactivity WHERE clanid=@c ORDER BY id DESC LIMIT 5", connection);
			IReadOnlyList<ClanActivity> result;
			try
			{
				command.Parameters.AddWithValue("@c", clanId);
				MySqlDataReader reader = await command.ExecuteReaderAsync();
				IReadOnlyList<ClanActivity> readOnlyList;
				try
				{
					List<ClanActivity> list = new List<ClanActivity>();
					while (await reader.ReadAsync())
					{
						list.Add(new ClanActivity(reader.GetString(0), reader.GetByte(1)));
					}
					readOnlyList = list;
				}
				finally
				{
					if (reader != null)
					{
						await reader.DisposeAsync();
					}
				}
				result = readOnlyList;
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
			return result;
		})) ?? Array.Empty<ClanActivity>();
	}

	public async Task<IReadOnlyList<ClanRankEntry>?> LoadClanRankingAsync(uint first)
	{
		return await QueryClanAsync(0, "LoadClanRankingAsync", async delegate(MySqlConnection connection)
		{
			MySqlCommand command = new MySqlCommand("SELECT name,emblem_bg,emblem_ribbon,emblem_pattern FROM claninfo ORDER BY exp DESC,id LIMIT 10 OFFSET @skip", connection);
			IReadOnlyList<ClanRankEntry> result;
			try
			{
				command.Parameters.AddWithValue("@skip", (long)Math.Max(1u, first) - 1L);
				MySqlDataReader reader = await command.ExecuteReaderAsync();
				IReadOnlyList<ClanRankEntry> readOnlyList;
				try
				{
					List<ClanRankEntry> list = new List<ClanRankEntry>();
					uint position = Math.Max(1u, first);
					while (await reader.ReadAsync())
					{
						list.Add(new ClanRankEntry(position++, new ClanEmblem(reader.GetByte(1), reader.GetByte(2), reader.GetByte(3)), reader.GetString(0)));
					}
					readOnlyList = list;
				}
				finally
				{
					if (reader != null)
					{
						await reader.DisposeAsync();
					}
				}
				result = readOnlyList;
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
			return result;
		});
	}

	public async Task<int> FindAccountByCharacterNameAsync(string name)
	{
		string name2 = name;
		return (await QueryClanAsync(0, "FindAccountByCharacterNameAsync", async delegate(MySqlConnection connection)
		{
			MySqlCommand command = new MySqlCommand("SELECT id FROM usergameinfo WHERE charname=@n UNION SELECT userid FROM characterinfo WHERE name=@n AND auth<>10 LIMIT 1", connection);
			int? result;
			try
			{
				command.Parameters.AddWithValue("@n", name2);
				result = Convert.ToInt32((await command.ExecuteScalarAsync()) ?? ((object)0));
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
			return result;
		})).GetValueOrDefault();
	}

	private async Task<T?> QueryClanAsync<T>(int clanId, string operation, Func<MySqlConnection, Task<T?>> query)
	{
		_ = 2;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			T result;
			try
			{
				await connection.OpenAsync();
				result = await query(connection);
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("clan", "{0}(clan={1}): {2}", operation, clanId, ex.Message);
			return default(T);
		}
	}

	private async Task<bool> RunClanTransactionAsync(string operation, Func<MySqlConnection, MySqlTransaction, Task<bool>> work)
	{
		_ = 6;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool flag;
				try
				{
					if (!(await work(connection, transaction)))
					{
						await transaction.RollbackAsync();
						flag = false;
					}
					else
					{
						await transaction.CommitAsync();
						flag = true;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("clan", "{0}: {1}", operation, ex.Message);
			return false;
		}
	}

	private static async Task<int> ScalarAsync(MySqlConnection connection, MySqlTransaction transaction, string sql, params (string Name, object Value)[] parameters)
	{
		MySqlCommand command = new MySqlCommand(sql, connection, transaction);
		int result;
		try
		{
			for (int i = 0; i < parameters.Length; i++)
			{
				var (parameterName, value) = parameters[i];
				command.Parameters.AddWithValue(parameterName, value);
			}
			object obj = await command.ExecuteScalarAsync();
			result = ((obj != null && !(obj is DBNull)) ? Convert.ToInt32(obj) : 0);
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static Task EnsureClanWarSchemaAsync(MySqlConnection connection)
	{
		return Exec(connection, "CREATE TABLE IF NOT EXISTS clan_war_ledger (match_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,clan_id INT NOT NULL,win TINYINT UNSIGNED NOT NULL,lose TINYINT UNSIGNED NOT NULL,draw TINYINT UNSIGNED NOT NULL,exp INT NOT NULL,players TINYINT UNSIGNED NOT NULL,created_at DATETIME(6) NOT NULL,PRIMARY KEY(match_id,clan_id)) ENGINE=InnoDB");
	}

	public async Task<ClanWarTotals?> SettleClanWarAsync(Guid matchId, IReadOnlyList<ClanWarSide> sides)
	{
		if (matchId == Guid.Empty || sides.Count == 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ClanWarTotals result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync();
				ClanWarTotals clanWarTotals;
				try
				{
					Dictionary<int, uint> clanPoints = new Dictionary<int, uint>();
					Dictionary<int, uint> memberPoints = new Dictionary<int, uint>();
					foreach (ClanWarSide side in sides)
					{
						if (!(await InsertClanWarLedgerAsync(connection, transaction, matchId, side)))
						{
							continue;
						}
						await ApplyClanWarSideAsync(connection, transaction, side);
						Dictionary<int, uint> dictionary = clanPoints;
						int clanId = side.ClanId;
						dictionary[clanId] = await ReadUIntAsync(connection, transaction, "SELECT COALESCE(point,0) FROM claninfo WHERE id=@id", side.ClanId);
						foreach (int item in side.UserIds.Distinct())
						{
							dictionary = memberPoints;
							clanId = item;
							dictionary[clanId] = await ReadUIntAsync(connection, transaction, "SELECT COALESCE(clanpoint,0) FROM usergameinfo WHERE id=@id", item);
						}
					}
					await transaction.CommitAsync();
					clanWarTotals = new ClanWarTotals(clanPoints, memberPoints);
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = clanWarTotals;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "SettleClanWarAsync({0}): {1}", matchId, ex.Message);
			return null;
		}
	}

	private static async Task<bool> InsertClanWarLedgerAsync(MySqlConnection connection, MySqlTransaction transaction, Guid matchId, ClanWarSide side)
	{
		MySqlCommand insert = new MySqlCommand("INSERT IGNORE INTO clan_war_ledger (match_id,clan_id,win,lose,draw,exp,players,created_at) VALUES(@match,@clan,@win,@lose,@draw,@exp,@players,UTC_TIMESTAMP(6))", connection, transaction);
		bool result;
		try
		{
			insert.Parameters.AddWithValue("@match", matchId.ToString("N"));
			insert.Parameters.AddWithValue("@clan", side.ClanId);
			insert.Parameters.AddWithValue("@win", side.Win);
			insert.Parameters.AddWithValue("@lose", side.Lose);
			insert.Parameters.AddWithValue("@draw", side.Draw);
			insert.Parameters.AddWithValue("@exp", side.Exp);
			insert.Parameters.AddWithValue("@players", Math.Min(side.UserIds.Count, 255));
			result = await insert.ExecuteNonQueryAsync() == 1;
		}
		finally
		{
			if (insert != null)
			{
				await insert.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task ApplyClanWarSideAsync(MySqlConnection connection, MySqlTransaction transaction, ClanWarSide side)
	{
		int[] users = side.UserIds.Distinct().ToArray();
		MySqlCommand clan = new MySqlCommand("UPDATE claninfo SET win=win+@win,lose=lose+@lose,draw=draw+@draw,exp=exp+@exp,point=COALESCE(point,0)+@points WHERE id=@clan", connection, transaction);
		try
		{
			clan.Parameters.AddWithValue("@win", side.Win);
			clan.Parameters.AddWithValue("@lose", side.Lose);
			clan.Parameters.AddWithValue("@draw", side.Draw);
			clan.Parameters.AddWithValue("@exp", side.Exp);
			clan.Parameters.AddWithValue("@points", (long)side.Exp * (long)users.Length);
			clan.Parameters.AddWithValue("@clan", side.ClanId);
			if (await clan.ExecuteNonQueryAsync() != 1)
			{
				throw new InvalidOperationException($"Clan {side.ClanId} no encontrado.");
			}
		}
		finally
		{
			if (clan != null)
			{
				await clan.DisposeAsync();
			}
		}
		if (side.Exp == 0 || users.Length == 0)
		{
			return;
		}
		string text = string.Join(",", users.Select((int _, int index) => "@u" + index));
		MySqlCommand members = new MySqlCommand("UPDATE usergameinfo SET clanpoint=COALESCE(clanpoint,0)+@exp WHERE clanid=@clan AND id IN (" + text + ")", connection, transaction);
		try
		{
			members.Parameters.AddWithValue("@exp", side.Exp);
			members.Parameters.AddWithValue("@clan", side.ClanId);
			for (int i = 0; i < users.Length; i++)
			{
				members.Parameters.AddWithValue("@u" + i, users[i]);
			}
			await members.ExecuteNonQueryAsync();
		}
		finally
		{
			if (members != null)
			{
				await members.DisposeAsync();
			}
		}
	}

	private static async Task<uint> ReadUIntAsync(MySqlConnection connection, MySqlTransaction transaction, string sql, int id)
	{
		MySqlCommand command = new MySqlCommand(sql, connection, transaction);
		uint result;
		try
		{
			command.Parameters.AddWithValue("@id", id);
			object obj = await command.ExecuteScalarAsync();
			bool flag = ((obj == null || obj is DBNull) ? true : false);
			result = (uint)((!flag) ? Math.Clamp(Convert.ToInt64(obj), 0L, 4294967295L) : 0u);
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	public async Task<ConsumeResult> AdvanceClassAsync(int userId, int characterId, uint goldCost)
	{
		if (userId <= 0 || characterId <= 0)
		{
			return default(ConsumeResult);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ConsumeResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				ConsumeResult consumeResult;
				try
				{
					bool flag = await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET gold=gold-@cost WHERE id=@u AND gold>=@cost", ("@cost", goldCost), ("@u", userId)) != 1;
					if (!flag)
					{
						flag = await ExecuteCountAsync(connection, transaction, "UPDATE characterinfo SET advance=@advance,level=1,exp=0,levelpoint=0,hit1=0,hit2=0,hit3=0,hit4=0,chit=0,hp=0,ap=0,attackspeed=0,speed=0,maxcp=0 WHERE id=@char AND userid=@u AND advance=0 AND Class<@dualist AND auth<>10", ("@advance", (byte)1), ("@char", characterId), ("@u", userId), ("@dualist", (byte)5)) != 1;
					}
					if (flag)
					{
						await transaction.RollbackAsync();
						consumeResult = default(ConsumeResult);
					}
					else
					{
						await ReturnStatBuffSpentAsync(connection, transaction, characterId);
						MySqlCommand gold = new MySqlCommand("SELECT gold FROM usergameinfo WHERE id=@u", connection, transaction);
						ConsumeResult consumeResult2;
						try
						{
							gold.Parameters.AddWithValue("@u", userId);
							uint remaining = checked((uint)Convert.ToInt64(await gold.ExecuteScalarAsync()));
							await transaction.CommitAsync();
							Log.Ok("level", "avance de clase: user={0} char={1} oro -{2} -> {3}", userId, characterId, goldCost, remaining);
							consumeResult2 = new ConsumeResult(Success: true, remaining);
						}
						finally
						{
							if (gold != null)
							{
								await gold.DisposeAsync();
							}
						}
						consumeResult = consumeResult2;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = consumeResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("level", "AdvanceClassAsync(user={0}, char={1}): {2}", userId, characterId, ex.Message);
			return default(ConsumeResult);
		}
	}

	public async Task<bool?> ChangeCharacterClassAsync(ClassChangeCommand request)
	{
		if (request.UserId <= 0 || request.CharacterId <= 0 || request.Consumable.Id <= 0 || !ClassChangeRules.IsValidChange(request.CurrentClass, request.NewClass))
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool? flag2;
				try
				{
					StoredItem consumable = await LoadStoredItemAsync(connection, transaction, request.UserId, request.Consumable.Id, 10082);
					MySqlCommand clock = new MySqlCommand("SELECT ((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))", connection, transaction);
					long now;
					try
					{
						now = Convert.ToInt64(await clock.ExecuteScalarAsync());
					}
					finally
					{
						if (clock != null)
						{
							await clock.DisposeAsync();
						}
					}
					clock = new MySqlCommand("SELECT COUNT(*) FROM useriteminfo WHERE userid=@u AND characterid=@char FOR UPDATE", connection, transaction);
					int equipped;
					try
					{
						clock.Parameters.AddWithValue("@u", request.UserId);
						clock.Parameters.AddWithValue("@char", request.CharacterId);
						equipped = Convert.ToInt32(await clock.ExecuteScalarAsync());
					}
					finally
					{
						if (clock != null)
						{
							await clock.DisposeAsync();
						}
					}
					bool flag = consumable == null || InventoryTimeRules.IsExpired(consumable.LimitTime, now) || !ClassChangeRules.CanChange(request.CurrentClass, request.NewClass, equipped);
					if (!flag)
					{
						flag = await ExecuteCountAsync(connection, transaction, "UPDATE characterinfo SET class=@new WHERE id=@char AND userid=@u AND class=@old AND auth<>10", ("@new", request.NewClass), ("@char", request.CharacterId), ("@u", request.UserId), ("@old", request.CurrentClass)) != 1;
					}
					if (flag)
					{
						await transaction.RollbackAsync();
						if (equipped > 0)
						{
							Log.Warn("shop", "Class Change rechazado: char={0} tiene {1} fila(s) equipada(s)", request.CharacterId, equipped);
						}
						flag2 = false;
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, consumable.Id, request.UserId);
						await transaction.CommitAsync();
						Log.Ok("shop", "Class Change: user={0} char={1} clase {2} -> {3}", request.UserId, request.CharacterId, request.CurrentClass, request.NewClass);
						flag2 = true;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "ChangeCharacterClassAsync(user={0}, char={1}): {2}", request.UserId, request.CharacterId, ex.Message);
			return null;
		}
	}

	private static async Task EnsureAppearanceSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "ALTER TABLE useriteminfo ADD COLUMN IF NOT EXISTS appearance INT NOT NULL DEFAULT 0");
		await Exec(connection, "ALTER TABLE pendingpresents ADD COLUMN IF NOT EXISTS appearance INT NOT NULL DEFAULT 0");
	}

	public async Task<int?> ComposeItemAsync(ComposeCommand request)
	{
		if (request.UserId <= 0 || !DistinctRows(request.Consumable, request.Form, request.Base))
		{
			return 0;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			int? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				int? num;
				try
				{
					if (!(await AllLiveAsync(connection, transaction, request.UserId, request.Consumable, request.Form, request.Base)))
					{
						await transaction.RollbackAsync();
						num = 0;
					}
					else
					{
						int formAppearance = await LoadAppearanceAsync(connection, transaction, request.Form.Id);
						int appearance = ComposeRules.AppearanceOf(request.Form.ItemId, formAppearance);
						if (await ExecuteCountAsync(connection, transaction, "UPDATE useriteminfo SET appearance=@a WHERE id=@row AND userid=@u AND characterid=0 AND itemid=@item AND appearance=0", ("@a", appearance), ("@row", request.Base.Id), ("@u", request.UserId), ("@item", request.Base.ItemId)) != 1)
						{
							await transaction.RollbackAsync();
							num = 0;
						}
						else
						{
							await DeleteInventoryItemAsync(connection, transaction, request.Consumable.Id, request.UserId);
							await DeleteInventoryItemAsync(connection, transaction, request.Form.Id, request.UserId);
							await transaction.CommitAsync();
							Log.Ok("shop", "Item Compose: user={0} fila={1} ({2}) apariencia {3} (forma fila {4}, consumible fila {5})", request.UserId, request.Base.Id, request.Base.ItemId, appearance, request.Form.Id, request.Consumable.Id);
							num = appearance;
						}
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "ComposeItemAsync(user={0}, fila={1}): {2}", request.UserId, request.Base.Id, ex.Message);
			return null;
		}
	}

	public async Task<bool?> RemoveComposeAsync(int userId, StorageItem remover, StorageItem target)
	{
		if (userId <= 0 || !DistinctRows(remover, target))
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool? flag2;
				try
				{
					bool flag = !(await AllLiveAsync(connection, transaction, userId, remover, target));
					if (!flag)
					{
						flag = await ExecuteCountAsync(connection, transaction, "UPDATE useriteminfo SET appearance=0 WHERE id=@row AND userid=@u AND characterid=0 AND itemid=@item AND appearance<>0", ("@row", target.Id), ("@u", userId), ("@item", target.ItemId)) != 1;
					}
					if (flag)
					{
						await transaction.RollbackAsync();
						flag2 = false;
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, remover.Id, userId);
						await transaction.CommitAsync();
						Log.Ok("shop", "Compose Remover: user={0} fila={1} ({2}) sin apariencia (removedor fila {3})", userId, target.Id, target.ItemId, remover.Id);
						flag2 = true;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "RemoveComposeAsync(user={0}, fila={1}): {2}", userId, target.Id, ex.Message);
			return null;
		}
	}

	public async Task<int?> ExtractItemAsync(ExtractCommand request)
	{
		if (request.UserId <= 0 || !DistinctRows(request.Consumable, request.Source, request.Target))
		{
			return 0;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			int? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				int? num;
				try
				{
					StoredItem source = await LoadStoredItemAsync(connection, transaction, request.UserId, request.Source.Id, request.Source.ItemId);
					bool flag = source == null || source.Level <= 0;
					if (!flag)
					{
						flag = !(await AllLiveAsync(connection, transaction, request.UserId, request.Consumable, request.Source, request.Target));
					}
					if (flag)
					{
						await transaction.RollbackAsync();
						num = 0;
					}
					else
					{
						flag = await ExecuteCountAsync(connection, transaction, "UPDATE useriteminfo SET level=@level WHERE id=@row AND userid=@u AND characterid=0 AND itemid=@item", ("@level", source.Level), ("@row", request.Target.Id), ("@u", request.UserId), ("@item", request.Target.ItemId)) != 1;
						if (!flag)
						{
							flag = await ExecuteCountAsync(connection, transaction, "UPDATE useriteminfo SET level=0 WHERE id=@row AND userid=@u AND characterid=0 AND itemid=@item", ("@row", source.Id), ("@u", request.UserId), ("@item", request.Source.ItemId)) != 1;
						}
						if (flag)
						{
							throw new InvalidOperationException("Objeto cambió durante la transacción.");
						}
						await DeleteInventoryItemAsync(connection, transaction, request.Consumable.Id, request.UserId);
						await transaction.CommitAsync();
						Log.Ok("shop", "Item Extract: user={0} +{1} de fila {2} ({3}) a fila {4} ({5}) (consumible fila {6})", request.UserId, source.Level, source.Id, request.Source.ItemId, request.Target.Id, request.Target.ItemId, request.Consumable.Id);
						num = source.Level;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "ExtractItemAsync(user={0}, fila={1}): {2}", request.UserId, request.Source.Id, ex.Message);
			return null;
		}
	}

	private static bool DistinctRows(params StorageItem[] items)
	{
		for (int i = 0; i < items.Length; i++)
		{
			if (items[i].Id <= 0)
			{
				return false;
			}
			for (int j = 0; j < i; j++)
			{
				if (items[j].Id == items[i].Id)
				{
					return false;
				}
			}
		}
		return true;
	}

	private static async Task<bool> AllLiveAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, params StorageItem[] items)
	{
		MySqlCommand clock = new MySqlCommand("SELECT ((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))", connection, transaction);
		long now;
		try
		{
			now = Convert.ToInt64(await clock.ExecuteScalarAsync());
		}
		finally
		{
			if (clock != null)
			{
				await clock.DisposeAsync();
			}
		}
		foreach (StorageItem storageItem in items)
		{
			StoredItem storedItem = await LoadStoredItemAsync(connection, transaction, userId, storageItem.Id, storageItem.ItemId);
			if (storedItem == null || InventoryTimeRules.IsExpired(storedItem.LimitTime, now))
			{
				return false;
			}
		}
		return true;
	}

	private static async Task<int> LoadAppearanceAsync(MySqlConnection connection, MySqlTransaction transaction, int rowId)
	{
		MySqlCommand command = new MySqlCommand("SELECT appearance FROM useriteminfo WHERE id=@row", connection, transaction);
		int result;
		try
		{
			command.Parameters.AddWithValue("@row", rowId);
			result = Convert.ToInt32(await command.ExecuteScalarAsync());
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	public async Task<int> LogUserConnectAsync(ConnectionLogStart start)
	{
		_ = 3;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			int result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("INSERT INTO loguserconnect (userid, username, serverid, userip, country, connecttime) VALUES (@uid, @uname, @sid, @ip, @country, NOW())", connection);
				int num2;
				try
				{
					command.Parameters.AddWithValue("@uid", start.UserId);
					command.Parameters.AddWithValue("@uname", start.UserName);
					command.Parameters.AddWithValue("@sid", start.ServerId);
					command.Parameters.AddWithValue("@ip", start.Ip);
					command.Parameters.AddWithValue("@country", start.Country);
					await command.ExecuteNonQueryAsync();
					int num = checked((int)command.LastInsertedId);
					Log.Debug("db", "loguserconnect: id={0} uid={1} '{2}' @ {3}", num, start.UserId, start.UserName, start.Ip);
					num2 = num;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = num2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "LogUserConnectAsync: {0}", ex.Message);
			return 0;
		}
	}

	public async Task UpdateConnectionRealIpAsync(int connectionLogId, string advertisedIp)
	{
		if (connectionLogId <= 0)
		{
			return;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("UPDATE loguserconnect SET RealIP=@ip WHERE id=@id", connection);
				try
				{
					command.Parameters.AddWithValue("@ip", advertisedIp);
					command.Parameters.AddWithValue("@id", connectionLogId);
					await command.ExecuteNonQueryAsync();
					Log.Debug("db", "loguserconnect: id={0} RealIP={1}", connectionLogId, advertisedIp);
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "UpdateConnectionRealIpAsync({0}): {1}", connectionLogId, ex.Message);
		}
	}

	public async Task CloseConnectionLogAsync(int connectionLogId, ushort reason)
	{
		if (connectionLogId <= 0)
		{
			return;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("UPDATE loguserconnect SET disconnecttime=NOW(), note=@reason WHERE id=@id", connection);
				try
				{
					command.Parameters.AddWithValue("@reason", reason);
					command.Parameters.AddWithValue("@id", connectionLogId);
					await command.ExecuteNonQueryAsync();
					Log.Debug("db", "loguserconnect: id={0} disconnect reason={1}", connectionLogId, reason);
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "CloseConnectionLogAsync({0}): {1}", connectionLogId, ex.Message);
		}
	}

	private static Task EnsureCreatureComboSchemaAsync(MySqlConnection connection)
	{
		return Exec(connection, "CREATE TABLE IF NOT EXISTS creaturecombogift (userid INT NOT NULL, giftid VARCHAR(64) NOT NULL, given DATETIME NOT NULL, PRIMARY KEY (userid, giftid))");
	}

	public async Task<bool> ClaimCreatureComboGiftAsync(int userId, string giftId, IReadOnlyList<int> itemIds)
	{
		if (userId <= 0 || giftId.Length == 0)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool flag;
				try
				{
					if (await ExecuteCountAsync(connection, transaction, "INSERT IGNORE INTO creaturecombogift(userid,giftid,given) VALUES(@u,@g,NOW())", ("@u", userId), ("@g", giftId)) != 1)
					{
						flag = false;
					}
					else
					{
						foreach (int itemId in itemIds)
						{
							await InsertPackagePresentAsync(connection, transaction, userId, itemId);
						}
						await transaction.CommitAsync();
						flag = true;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "ClaimCreatureComboGiftAsync(user={0}, regalo={1}): {2}", userId, giftId, ex.Message);
			return false;
		}
	}

	public WorldDatabase(WorldConfig.DbConfig cfg, WorldConfig.DbConfig? userCfg = null)
	{
		_conn = cfg.ConnectionString;
		_userConn = (userCfg ?? cfg).ConnectionString;
	}

	public async Task<bool> PingAsync()
	{
		_ = 3;
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			bool result;
			try
			{
				await c.OpenAsync();
				MySqlCommand cmd = new MySqlCommand("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE()", c);
				bool flag;
				try
				{
					long num = Convert.ToInt64(await cmd.ExecuteScalarAsync());
					Log.Ok("db", "conectado — {0} tablas en la base de datos", num);
					flag = true;
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "No se pudo conectar: {0}", ex.Message);
			return false;
		}
	}

	public async Task EnsureSchemaAsync()
	{
		_ = 94;
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			try
			{
				await c.OpenAsync();
				await Exec(c, "ALTER TABLE itembox ADD COLUMN IF NOT EXISTS qslot TINYINT NOT NULL DEFAULT 0");
				await Exec(c, "ALTER TABLE itembox ADD COLUMN IF NOT EXISTS level TINYINT NOT NULL DEFAULT 0");
				await Exec(c, "ALTER TABLE itembox ADD COLUMN IF NOT EXISTS boxslot SMALLINT NULL");
				await Exec(c, "ALTER TABLE usergameinfo MODIFY stagelevelfree BIGINT NOT NULL DEFAULT 0");
				await Exec(c, "UPDATE usergameinfo SET slot=3 WHERE slot<3");
				await Exec(c, "UPDATE usergameinfo g SET g.slot=3 WHERE g.slot=4 AND NOT EXISTS (SELECT 1 FROM logbuycashitem l                 WHERE l.userid=g.id AND l.itemid=10007) AND NOT EXISTS (SELECT 1 FROM characterinfo ch                 WHERE ch.userid=g.id AND ch.auth<>10 AND ch.slot=3)");
				await Exec(c, "ALTER TABLE usergameinfo MODIFY slot TINYINT NOT NULL DEFAULT 3");
				await Exec(c, "ALTER TABLE characterinfo MODIFY name VARCHAR(12) NOT NULL");
				await EnsureStatExtensionSchemaAsync(c);
				await EnsurePeriodStartSchemaAsync(c);
				await EnsurePostStampSchemaAsync(c);
				await EnsureRCashSchemaAsync(c);
				await EnsureLimitedSaleSchemaAsync(c);
				await EnsureAppearanceSchemaAsync(c);
				await EnsureDyeSchemaAsync(c);
				await EnsureSocketSchemaAsync(c);
				await EnsureRefineSchemaAsync(c);
				await EnsureGradeSchemaAsync(c);
				await EnsurePresentRowStateSchemaAsync(c);
				await EnsureGachaSchemaAsync(c);
				await EnsureClanSchemaAsync(c);
				await EnsureLadderSchemaAsync(c);
				await EnsureInnoDbAsync(c, "characterinfo");
				await EnsureInnoDbAsync(c, "usergameinfo");
				await EnsureInnoDbAsync(c, "useriteminfo");
				await EnsureInnoDbAsync(c, "itembox");
				await EnsureInnoDbAsync(c, "userstageinfo");
				await EnsureInnoDbAsync(c, "cash");
				await EnsureInnoDbAsync(c, "couponinfo");
				await EnsureInnoDbAsync(c, "logcoupon");
				await EnsureInnoDbAsync(c, "logcharstateclear");
				await EnsureInnoDbAsync(c, "logchangecharname");
				await EnsureInnoDbAsync(c, "logbuycashitem");
				await EnsureInnoDbAsync(c, "logbuypoweruser");
				await EnsureInnoDbAsync(c, "loguseritem");
				await EnsureInnoDbAsync(c, "pendingpresents");
				await EnsureInnoDbAsync(c, "logpresent");
				await Exec(c, "CREATE TABLE IF NOT EXISTS logdeletecharacter (id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,userid INT NOT NULL,charname VARCHAR(11) NOT NULL,deletetime DATETIME(6) NOT NULL,level TINYINT UNSIGNED NOT NULL,mode TINYINT UNSIGNED NOT NULL,INDEX ix_logdeletecharacter_user(userid,deletetime)) ENGINE=InnoDB");
				await Exec(c, "ALTER TABLE logdeletecharacter ADD COLUMN IF NOT EXISTS mode TINYINT UNSIGNED NOT NULL DEFAULT 0");
				await Exec(c, "ALTER TABLE logdeletecharacter MODIFY charname VARCHAR(12) NOT NULL");
				await Exec(c, "ALTER TABLE logdeletecharacter ADD INDEX IF NOT EXISTS ix_logdeletecharacter_user (userid,deletetime)");
				await EnsureInnoDbAsync(c, "logdeletecharacter");
				await EnsureLogIdentityAsync(c, "logdeletecharacter");
				await EnsureInnoDbAsync(c, "lotto");
				await MigrateLegacyItemBoxAsync(c);
				await NormalizeItemSerialsAsync(c);
				await EnsureItemSerialIndexAsync(c);
				await EnsureLogIdentityAsync(c, "logcoupon");
				await EnsureLogIdentityAsync(c, "logcharstateclear");
				await EnsureLogIdentityAsync(c, "logchangecharname");
				await Exec(c, "ALTER TABLE logchangecharname MODIFY charname_prev VARCHAR(12) NOT NULL");
				await EnsureLogIdentityAsync(c, "logbuycashitem");
				await EnsureLogIdentityAsync(c, "logbuypoweruser");
				await EnsureLogIdentityAsync(c, "loguseritem");
				await Exec(c, "ALTER TABLE usergameinfo ADD INDEX IF NOT EXISTS ix_usergameinfo_buddyname (buddyname)");
				await Exec(c, "ALTER TABLE characterinfo ADD UNIQUE INDEX IF NOT EXISTS ux_characterinfo_name (name)");
				await Exec(c, "CREATE TABLE IF NOT EXISTS pu_config ( id TINYINT NOT NULL PRIMARY KEY, price INT NOT NULL DEFAULT 8000, renewal_price INT NOT NULL DEFAULT 6000, bonus_points SMALLINT NOT NULL DEFAULT 5, duration_days SMALLINT NOT NULL DEFAULT 30, exp_mult DECIMAL(4,2) NOT NULL DEFAULT 1.50, gold_mult DECIMAL(4,2) NOT NULL DEFAULT 1.00, promo_active TINYINT(1) NOT NULL DEFAULT 0, promo_exp_mult DECIMAL(4,2) NOT NULL DEFAULT 2.00, promo_gold_mult DECIMAL(4,2) NOT NULL DEFAULT 1.00, promo_start DATETIME NULL, promo_end DATETIME NULL)");
				await Exec(c, "INSERT IGNORE INTO pu_config (id) VALUES (1)");
				await Exec(c, "ALTER TABLE pu_config ADD COLUMN IF NOT EXISTS renewal_price INT NOT NULL DEFAULT 6000 AFTER price");
				await Exec(c, "ALTER TABLE pu_config ADD COLUMN IF NOT EXISTS config_version TINYINT UNSIGNED NOT NULL DEFAULT 0");
				await Exec(c, "UPDATE pu_config SET bonus_points=5,config_version=2 WHERE id=1 AND config_version<2");
				await Exec(c, "ALTER TABLE pu_config MODIFY gold_mult DECIMAL(4,2) NOT NULL DEFAULT 1.00");
				await Exec(c, "ALTER TABLE pu_config MODIFY promo_gold_mult DECIMAL(4,2) NOT NULL DEFAULT 1.00");
				await Exec(c, "UPDATE pu_config SET gold_mult=IF(gold_mult=1.50,1.00,gold_mult),promo_gold_mult=IF(promo_gold_mult=2.00,1.00,promo_gold_mult),config_version=3 WHERE id=1 AND config_version<3");
				await Exec(c, "CREATE TABLE IF NOT EXISTS enchant_catalyzer ( catalyzer_id INT NOT NULL PRIMARY KEY, name VARCHAR(32) NOT NULL DEFAULT '', base_success DECIMAL(4,3) NOT NULL DEFAULT 0.900, decay DECIMAL(4,3) NOT NULL DEFAULT 0.070, level_cap TINYINT NOT NULL DEFAULT 14)");
				await Exec(c, "INSERT IGNORE INTO enchant_catalyzer (catalyzer_id,name,base_success,decay,level_cap) VALUES (13001,'Mithril',0.700,0.060,14), (13002,'Adamantium',0.850,0.060,14), (13003,'Orehalcon',0.900,0.050,14), (13004,'Ereutel',0.750,0.040,9), (13005,'Core',0.950,0.030,14), (13050,'Apatite',0.600,0.005,19), (13051,'Peridot',0.650,0.005,39), (13052,'Tanzanite',0.700,0.005,59), (13053,'Enstatite',0.750,0.005,98), (13054,'Diopside',0.900,0.005,98)");
				await Exec(c, "CREATE TABLE IF NOT EXISTS enchant_config ( id TINYINT NOT NULL PRIMARY KEY, jewel_floor DECIMAL(4,3) NOT NULL DEFAULT 0.050, jewel_bonus DECIMAL(4,3) NOT NULL DEFAULT 0.030, event_mult DECIMAL(4,2) NOT NULL DEFAULT 1.00, pu_mult DECIMAL(4,2) NOT NULL DEFAULT 1.00, floor_min DECIMAL(4,3) NOT NULL DEFAULT 0.050, ceil_max DECIMAL(4,3) NOT NULL DEFAULT 0.980, downgrade_lo DECIMAL(4,3) NOT NULL DEFAULT 0.120, downgrade_hi DECIMAL(4,3) NOT NULL DEFAULT 0.300)");
				await Exec(c, "INSERT IGNORE INTO enchant_config (id) VALUES (1)");
				await EnsureEnchantLedgerSchemaAsync(c);
				await EnsureChatSchemaAsync(c);
				await EnsureLauncherTicketSchemaAsync(c);
				await EnsureAccessBanSchemaAsync(c);
				await EnsureMatchSettlementSchemaAsync(c);
				await EnsureClanWarSchemaAsync(c);
				await EnsureGamePointSettlementSchemaAsync(c);
				await EnsureStageSettlementSchemaAsync(c);
				await EnsureDualistClassSchemaAsync(c);
				await EnsureTimedEffectSchemaAsync(c);
				await EnsureLetterAlphabetSchemaAsync(c);
				await EnsureStatBuffSchemaAsync(c);
				await EnsureStatBuffSpentSchemaAsync(c);
				await EnsureLuckyKeySchemaAsync(c);
				await EnsureLoginRewardSchemaAsync(c);
				await EnsureTutorialQuestOfferSchemaAsync(c);
				await EnsureCreatureComboSchemaAsync(c);
				await EnsureReferralSchemaAsync(c);
				await EnsureEventBlock2SchemaAsync(c);
				await EnsureEventBlock3SchemaAsync(c);
				await EnsurePowerPackSchemaAsync(c);
				await EnsureLevelPointSchemaAsync(c);
				await EnsureKillRankingSchemaAsync(c);
				await EnsureQueryIndexesAsync(c);
				await Exec(c, "INSERT IGNORE INTO cash(id,cash) SELECT LEFT(name,16),0 FROM usergameinfo");
				Log.Ok("db", "base de datos verificada (inventario, economía, chat, launcher y liquidaciones)");
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "EnsureSchemaAsync: {0}", ex.Message);
		}
	}

	private static async Task EnsureDualistClassSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "INSERT IGNORE INTO classinfo (Class,hp,ap,maxcp,speed,attackspeed,chit,hit4,hit3,hit2,hit1) VALUES (5,50,50,50,50,50,50,50,50,50,50)");
		await Exec(connection, "INSERT INTO classlevelinfo (Class,level,exp) SELECT 5, level, exp FROM classlevelinfo WHERE Class=0 AND NOT EXISTS (SELECT 1 FROM classlevelinfo WHERE Class=5)");
	}

	private static async Task EnsureQueryIndexesAsync(MySqlConnection c)
	{
		string[] array = new string[3] { "claninfo", "clanrankp", "clanschedule" };
		foreach (string table in array)
		{
			await EnsureInnoDbAsync(c, table);
		}
		string[] array2 = new string[10] { "ALTER TABLE useriteminfo ADD INDEX IF NOT EXISTS ix_useriteminfo_user_char_slot (userid,characterid,slot)", "ALTER TABLE useriteminfo ADD INDEX IF NOT EXISTS ix_useriteminfo_char_slot (characterid,slot)", "ALTER TABLE characterinfo ADD INDEX IF NOT EXISTS ix_characterinfo_user_slot (userid,slot)", "ALTER TABLE pendingpresents ADD INDEX IF NOT EXISTS ix_pendingpresents_user (user_id,id)", "ALTER TABLE logpresent ADD INDEX IF NOT EXISTS ix_logpresent_user (user_id)", "ALTER TABLE usergameinfo ADD UNIQUE INDEX IF NOT EXISTS ux_usergameinfo_name (name)", "ALTER TABLE claninfo ADD UNIQUE INDEX IF NOT EXISTS ux_claninfo_name (name)", "ALTER TABLE usergameinfo ADD INDEX IF NOT EXISTS ix_usergameinfo_clanid (clanid)", "ALTER TABLE usergameinfo ADD INDEX IF NOT EXISTS ix_usergameinfo_treeuppername (treeuppername)", "ALTER TABLE clanrankp ADD INDEX IF NOT EXISTS ix_clanrankp_clanid (clanid)" };
		array = array2;
		foreach (string sql in array)
		{
			try
			{
				await Exec(c, sql);
			}
			catch (MySqlException ex)
			{
				Log.Warn("db", "índice omitido ({0}): {1}", sql, ex.Message);
			}
		}
	}

	private static async Task Exec(MySqlConnection c, string sql)
	{
		MySqlCommand cmd = new MySqlCommand(sql, c);
		try
		{
			await cmd.ExecuteNonQueryAsync();
		}
		finally
		{
			if (cmd != null)
			{
				await cmd.DisposeAsync();
			}
		}
	}

	private static async Task EnsureChatSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "CREATE TABLE IF NOT EXISTS chat_mute (account_id VARCHAR(16) NOT NULL PRIMARY KEY,muted_until DATETIME(6) NOT NULL,reason VARCHAR(100) NOT NULL,operator_id VARCHAR(64) NOT NULL,updated_at DATETIME(6) NOT NULL) ENGINE=InnoDB");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS chat_block (owner_account_id VARCHAR(16) NOT NULL,blocked_account_id VARCHAR(16) NOT NULL,created_at DATETIME(6) NOT NULL,PRIMARY KEY(owner_account_id,blocked_account_id)) ENGINE=InnoDB");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS chat_moderation_log(id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,sender_account VARCHAR(16) NOT NULL,target_account VARCHAR(16) NOT NULL,scope TINYINT UNSIGNED NOT NULL,action TINYINT UNSIGNED NOT NULL,rule VARCHAR(128) NOT NULL,original_length INT UNSIGNED NOT NULL,result_length INT UNSIGNED NOT NULL,content_sha256 CHAR(64) NOT NULL,created_at DATETIME(6) NOT NULL,INDEX ix_chat_moderation_sender(sender_account,created_at)) ENGINE=InnoDB");
	}

	private static async Task EnsureLauncherTicketSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "CREATE TABLE IF NOT EXISTS launcher_ticket (token_hash BINARY(32) NOT NULL PRIMARY KEY,account_id VARCHAR(16) NOT NULL,app_id INT NULL,build_version INT NULL,expires_at DATETIME(6) NOT NULL,used_at DATETIME(6) NULL,created_at DATETIME(6) NOT NULL,INDEX ix_launcher_ticket_account(account_id,expires_at)) ENGINE=InnoDB");
		string[] migrationSql = LauncherTicketSchema.MigrationSql;
		foreach (string sql in migrationSql)
		{
			await Exec(connection, sql);
		}
	}

	private static async Task EnsureInnoDbAsync(MySqlConnection c, string table)
	{
		MySqlCommand check = new MySqlCommand("SELECT ENGINE FROM information_schema.tables WHERE table_schema=DATABASE() AND table_name=@table", c);
		try
		{
			check.Parameters.AddWithValue("@table", table);
			if (!string.Equals(Convert.ToString(await check.ExecuteScalarAsync()), "InnoDB", StringComparison.OrdinalIgnoreCase))
			{
				await Exec(c, "ALTER TABLE `" + table + "` ENGINE=InnoDB");
			}
		}
		finally
		{
			if (check != null)
			{
				await check.DisposeAsync();
			}
		}
	}

	private static async Task EnsureLogIdentityAsync(MySqlConnection c, string table)
	{
		MySqlCommand check = new MySqlCommand("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name=@table AND column_name='id'", c);
		try
		{
			check.Parameters.AddWithValue("@table", table);
			if (Convert.ToInt32(await check.ExecuteScalarAsync()) != 0)
			{
				return;
			}
			MySqlCommand primary = new MySqlCommand("SELECT COUNT(*) FROM information_schema.table_constraints WHERE table_schema=DATABASE() AND table_name=@table AND constraint_type='PRIMARY KEY'", c);
			try
			{
				primary.Parameters.AddWithValue("@table", table);
				string value = ((Convert.ToInt32(await primary.ExecuteScalarAsync()) != 0) ? "DROP PRIMARY KEY, " : "");
				await Exec(c, $"ALTER TABLE `{table}` {value}ADD COLUMN id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY FIRST");
			}
			finally
			{
				if (primary != null)
				{
					await primary.DisposeAsync();
				}
			}
		}
		finally
		{
			if (check != null)
			{
				await check.DisposeAsync();
			}
		}
	}

	private static async Task EnsureItemSerialIndexAsync(MySqlConnection connection)
	{
		List<string> columns = new List<string>();
		MySqlCommand command = new MySqlCommand("SELECT column_name FROM information_schema.statistics WHERE table_schema=DATABASE() AND table_name='useriteminfo' AND index_name=@index ORDER BY seq_in_index", connection);
		try
		{
			command.Parameters.AddWithValue("@index", "ux_useriteminfo_item_sn");
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			try
			{
				while (await reader.ReadAsync())
				{
					columns.Add(reader.GetString(0));
				}
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		if (columns.Count != 2 || !string.Equals(columns[0], "sn_type", StringComparison.OrdinalIgnoreCase) || !string.Equals(columns[1], "item_sn", StringComparison.OrdinalIgnoreCase))
		{
			if (columns.Count > 0)
			{
				await Exec(connection, "ALTER TABLE useriteminfo DROP INDEX `ux_useriteminfo_item_sn`");
			}
			await Exec(connection, "ALTER TABLE useriteminfo ADD UNIQUE INDEX ux_useriteminfo_item_sn (sn_type,item_sn)");
		}
	}

	public async Task<PuConfig> LoadPuConfigAsync()
	{
		PuConfig cfg = new PuConfig();
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			try
			{
				await c.OpenAsync();
				MySqlCommand cmd = new MySqlCommand("SELECT price,renewal_price,bonus_points,duration_days,exp_mult,gold_mult,promo_active,promo_exp_mult,promo_gold_mult,promo_start,promo_end FROM pu_config WHERE id=1", c);
				try
				{
					MySqlDataReader r = await cmd.ExecuteReaderAsync();
					try
					{
						if (await r.ReadAsync())
						{
							cfg.Price = r.GetInt32(0);
							cfg.RenewalPrice = r.GetInt32(1);
							cfg.BonusPoints = r.GetInt32(2);
							cfg.DurationDays = r.GetInt32(3);
							cfg.ExpMult = (double)r.GetDecimal(4);
							cfg.GoldMult = (double)r.GetDecimal(5);
							cfg.PromoActive = r.GetInt32(6) != 0;
							cfg.PromoExpMult = (double)r.GetDecimal(7);
							cfg.PromoGoldMult = (double)r.GetDecimal(8);
							cfg.PromoStart = (r.IsDBNull(9) ? null : new DateTime?(r.GetDateTime(9)));
							cfg.PromoEnd = (r.IsDBNull(10) ? null : new DateTime?(r.GetDateTime(10)));
						}
					}
					finally
					{
						if (r != null)
						{
							await r.DisposeAsync();
						}
					}
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadPuConfigAsync: {0}", ex.Message);
		}
		return cfg;
	}

	public async Task<EnchantConfig> LoadEnchantConfigAsync()
	{
		EnchantConfig cfg = new EnchantConfig();
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			try
			{
				await c.OpenAsync();
				MySqlCommand cmd = new MySqlCommand("SELECT catalyzer_id,base_success,decay,level_cap FROM enchant_catalyzer", c);
				try
				{
					MySqlDataReader r = await cmd.ExecuteReaderAsync();
					try
					{
						while (await r.ReadAsync())
						{
							cfg.SetCatalyzer(r.GetInt32(0), new EnchantConfig.Catalyzer((double)r.GetDecimal(1), (double)r.GetDecimal(2), Convert.ToInt32(r.GetValue(3))));
						}
					}
					finally
					{
						if (r != null)
						{
							await r.DisposeAsync();
						}
					}
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
				cmd = new MySqlCommand("SELECT level,success FROM enchant_high_level", c);
				try
				{
					MySqlDataReader r = await cmd.ExecuteReaderAsync();
					try
					{
						while (await r.ReadAsync())
						{
							cfg.SetHighLevel(Convert.ToInt32(r.GetValue(0)), (double)r.GetDecimal(1));
						}
					}
					finally
					{
						if (r != null)
						{
							await r.DisposeAsync();
						}
					}
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
				cmd = new MySqlCommand("SELECT jewel_floor,jewel_bonus,event_mult,pu_mult,floor_min,ceil_max,downgrade_lo,downgrade_hi,config_version,original_outcomes FROM enchant_config WHERE id=1", c);
				try
				{
					MySqlDataReader r = await cmd.ExecuteReaderAsync();
					try
					{
						if (await r.ReadAsync())
						{
							cfg.JewelFloor = (double)r.GetDecimal(0);
							cfg.JewelBonus = (double)r.GetDecimal(1);
							cfg.EventMult = (double)r.GetDecimal(2);
							cfg.PuMult = (double)r.GetDecimal(3);
							cfg.FloorMin = (double)r.GetDecimal(4);
							cfg.CeilMax = (double)r.GetDecimal(5);
							cfg.DowngradeLo = (double)r.GetDecimal(6);
							cfg.DowngradeHi = (double)r.GetDecimal(7);
							cfg.Version = r.GetInt32(8);
							cfg.UseOriginalOutcomes = r.GetBoolean(9);
						}
					}
					finally
					{
						if (r != null)
						{
							await r.DisposeAsync();
						}
					}
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadEnchantConfigAsync: {0}", ex.Message);
		}
		return cfg;
	}

	public async Task<Account?> AuthenticateCredentialAsync(string id, string credential, bool allowPasswordLogin, LauncherBuildIdentity? requiredBuild = null)
	{
		_ = 3;
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			Account result;
			try
			{
				await c.OpenAsync();
				if (!LauncherTicketToken.IsValidFormat(credential))
				{
					goto IL_0148;
				}
				Account account = await ConsumeTicketAsync(c, id, credential, requiredBuild);
				if (account == null)
				{
					goto IL_0148;
				}
				result = account;
				goto end_IL_00a9;
				IL_0148:
				result = (allowPasswordLogin ? (await AuthenticatePasswordAsync(c, id, credential)) : null);
				end_IL_00a9:;
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "AuthenticateCredentialAsync('{0}'): {1}", id, ex.Message);
			return null;
		}
	}

	public Task<Account?> AuthenticateAsync(string id, string password)
	{
		return AuthenticateCredentialAsync(id, password, allowPasswordLogin: true);
	}

	private static async Task<Account?> ConsumeTicketAsync(MySqlConnection connection, string id, string ticket, LauncherBuildIdentity? requiredBuild)
	{
		LauncherBuildIdentity build = requiredBuild.GetValueOrDefault();
		MySqlTransaction transaction = await connection.BeginTransactionAsync();
		Account result;
		try
		{
			MySqlCommand consume = new MySqlCommand("UPDATE launcher_ticket SET used_at=UTC_TIMESTAMP(6) WHERE token_hash=@hash AND account_id=@id AND used_at IS NULL AND expires_at>UTC_TIMESTAMP(6) AND (@app=0 OR (app_id=@app AND build_version=@build))", connection, transaction);
			Account account2;
			try
			{
				consume.Parameters.Add("@hash", MySqlDbType.Binary, 32).Value = LauncherTicketToken.Hash(ticket);
				consume.Parameters.AddWithValue("@id", id);
				consume.Parameters.AddWithValue("@app", build.AppId);
				consume.Parameters.AddWithValue("@build", build.BuildVersion);
				if (await consume.ExecuteNonQueryAsync() != 1)
				{
					account2 = null;
				}
				else
				{
					Account account = await ReadAccountAsync(connection, transaction, id, null);
					if (account == null)
					{
						account2 = null;
					}
					else
					{
						await transaction.CommitAsync();
						account2 = account;
					}
				}
			}
			finally
			{
				if (consume != null)
				{
					await consume.DisposeAsync();
				}
			}
			result = account2;
		}
		finally
		{
			if (transaction != null)
			{
				await transaction.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<Account?> AuthenticatePasswordAsync(MySqlConnection connection, string id, string password)
	{
		return await ReadAccountAsync(connection, null, id, password);
	}

	private static async Task<Account?> ReadAccountAsync(MySqlConnection connection, MySqlTransaction? transaction, string id, string? password)
	{
		MySqlCommand command = new MySqlCommand("SELECT password,Authority,country FROM user WHERE id=@id", connection, transaction);
		Account result;
		try
		{
			command.Parameters.AddWithValue("@id", id);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			Account account;
			try
			{
				account = ((!(await reader.ReadAsync())) ? null : ((password == null || PasswordsEqual(reader.GetString(0), password)) ? new Account
				{
					Id = id,
					Authority = ((!reader.IsDBNull(1)) ? reader.GetInt32(1) : 0),
					Country = ((!reader.IsDBNull(2)) ? reader.GetInt32(2) : 0)
				} : null));
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = account;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static bool PasswordsEqual(string expected, string supplied)
	{
		byte[] bytes = Encoding.UTF8.GetBytes(expected);
		byte[] bytes2 = Encoding.UTF8.GetBytes(supplied);
		if (bytes.Length == bytes2.Length)
		{
			return CryptographicOperations.FixedTimeEquals(bytes, bytes2);
		}
		return false;
	}

	public async Task<GameInfo?> LoadGameInfoAsync(string accountName)
	{
		_ = 5;
		checked
		{
			try
			{
				MySqlConnection c = new MySqlConnection(_conn);
				GameInfo result;
				try
				{
					await c.OpenAsync();
					MySqlCommand cmd = new MySqlCommand("SELECT id,name,charname,buddyname,tutorial,gold,ban,IFNULL(BanReason,''),powerlevelpoint,powertime,NULLIF(powertimedate,'0000-00-00 00:00:00'),(powertimedate > NOW()),bag,IFNULL(slot,3),stagelevelfree,clanid,(TO_DAYS(NOW())*1440+HOUR(NOW())*60+MINUTE(NOW())),COALESCE(clangrade,0) FROM usergameinfo WHERE name=@n LIMIT 1", c);
					GameInfo gameInfo2;
					try
					{
						cmd.Parameters.AddWithValue("@n", accountName);
						MySqlDataReader r = await cmd.ExecuteReaderAsync();
						GameInfo gameInfo;
						try
						{
							gameInfo = ((await r.ReadAsync()) ? new GameInfo
							{
								Id = r.GetInt32(0),
								Name = r.GetString(1),
								CharName = r.GetString(2),
								BuddyName = r.GetString(3),
								TutorialClear = (r.GetInt32(4) != 0),
								Gold = r.GetInt32(5),
								Ban = (r.GetInt32(6) != 0),
								BanReason = r.GetString(7),
								PowerLevelPoint = r.GetInt32(8),
								PowerTimeMarker = (uint)Math.Max(0L, r.GetInt64(9)),
								PuExpiresAt = (r.IsDBNull(10) ? null : new DateTime?(r.GetDateTime(10))),
								PuActive = (!r.IsDBNull(11) && r.GetInt32(11) != 0),
								Bag = (byte)r.GetInt32(12),
								CharacterSlots = CharacterSlotPolicy.Normalize(r.GetInt32(13)),
								StageLevelFreeMarker = (uint)r.GetInt64(14),
								ClanId = ((!r.IsDBNull(15)) ? r.GetInt32(15) : 0),
								CurrentMinuteMarker = (uint)r.GetInt64(16),
								ClanGrade = unchecked((byte)Math.Clamp(r.GetInt32(17), 0, 4))
							} : null);
						}
						finally
						{
							if (r != null)
							{
								await r.DisposeAsync();
							}
						}
						gameInfo2 = gameInfo;
					}
					finally
					{
						if (cmd != null)
						{
							await cmd.DisposeAsync();
						}
					}
					result = gameInfo2;
				}
				finally
				{
					if (c != null)
					{
						await c.DisposeAsync();
					}
				}
				return result;
			}
			catch (Exception ex)
			{
				Log.Error("db", "LoadGameInfoAsync('{0}'): {1}", accountName, ex.Message);
				return null;
			}
		}
	}

	public async Task<List<UserItem>> LoadItemsAsync(int characterId)
	{
		List<UserItem> list = new List<UserItem>();
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			try
			{
				await c.OpenAsync();
				MySqlCommand cmd = new MySqlCommand("SELECT i.id,i.userid,i.characterid,i.itemid,i.item_sn,i.sn_type,i.level,i.limittime,i.slot,i.exp,i.appearance,i.periodstart,i.postmark,s.s0,s.s1,s.s2,s.s3,s.s4,s.s5,g.grade,g.bless,g.options,i.dyecolor FROM useriteminfo i LEFT JOIN useritemsocket s ON s.row_id=i.id AND s.userid=i.userid LEFT JOIN useritemgrade g ON g.row_id=i.id AND g.userid=i.userid WHERE i.characterid=@c AND (i.limittime=0 OR i.limittime>=((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())))", c);
				try
				{
					cmd.Parameters.AddWithValue("@c", characterId);
					MySqlDataReader r = await cmd.ExecuteReaderAsync();
					try
					{
						while (await r.ReadAsync())
						{
							list.Add(new UserItem
							{
								Id = r.GetInt32(0),
								UserId = r.GetInt32(1),
								CharacterId = r.GetInt32(2),
								ItemId = r.GetInt32(3),
								ItemSn = r.GetInt32(4),
								SnType = (byte)r.GetInt32(5),
								Level = (byte)r.GetInt32(6),
								LimitTime = r.GetInt32(7),
								Slot = (byte)r.GetInt32(8),
								Exp = r.GetInt64(9),
								Appearance = r.GetInt32(10),
								PeriodStart = r.GetInt32(11),
								Posted = (r.GetInt32(12) != 0),
								Sockets = (r.IsDBNull(13) ? null : ReadSockets(r, 13)),
								Grade = (r.IsDBNull(19) ? null : ReadGrade(r, 19)),
								DyeColor = Convert.ToUInt32(r.GetValue(22))
							});
						}
					}
					finally
					{
						if (r != null)
						{
							await r.DisposeAsync();
						}
					}
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadItemsAsync({0}): {1}", characterId, ex.Message);
		}
		return list;
	}

	public async Task<int> GetCashAsync(string accountId)
	{
		_ = 3;
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			int result;
			try
			{
				await c.OpenAsync();
				MySqlCommand cmd = new MySqlCommand("SELECT cash+rcash FROM cash WHERE id=@id", c);
				int num;
				try
				{
					cmd.Parameters.AddWithValue("@id", accountId);
					object obj = await cmd.ExecuteScalarAsync();
					num = ((obj != null && !(obj is DBNull)) ? Convert.ToInt32(obj) : 0);
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "GetCashAsync({0}): {1}", accountId, ex.Message);
			return 0;
		}
	}

	public async Task EnsureCashWalletAsync(string accountId)
	{
		if (string.IsNullOrWhiteSpace(accountId))
		{
			return;
		}
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			try
			{
				await c.OpenAsync();
				MySqlCommand cmd = new MySqlCommand("INSERT IGNORE INTO cash(id,cash) VALUES(@id,0)", c);
				try
				{
					cmd.Parameters.AddWithValue("@id", accountId);
					await cmd.ExecuteNonQueryAsync();
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "EnsureCashWalletAsync('{0}'): {1}", accountId, ex.Message);
		}
	}

	public async Task AddGoldAsync(int usergameinfoId, int delta)
	{
		_ = 3;
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			try
			{
				await c.OpenAsync();
				MySqlCommand cmd = new MySqlCommand("UPDATE usergameinfo SET gold=GREATEST(0, gold+@d) WHERE id=@id", c);
				try
				{
					cmd.Parameters.AddWithValue("@d", delta);
					cmd.Parameters.AddWithValue("@id", usergameinfoId);
					await cmd.ExecuteNonQueryAsync();
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "AddGoldAsync({0},{1}): {2}", usergameinfoId, delta, ex.Message);
		}
	}

	public async Task<List<ItemDef>> LoadItemDefsAsync()
	{
		List<ItemDef> list = new List<ItemDef>();
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			try
			{
				await c.OpenAsync();
				MySqlCommand cmd = new MySqlCommand("SELECT id,type,Class,level,shop,gold,cash,hit1,hit2,hit3,hit4,chit,ap,hp,maxcp,power FROM iteminfo", c);
				try
				{
					MySqlDataReader r = await cmd.ExecuteReaderAsync();
					try
					{
						while (await r.ReadAsync())
						{
							list.Add(new ItemDef
							{
								Id = r.GetInt32(0),
								Type = (byte)r.GetInt32(1),
								Class = (byte)r.GetInt32(2),
								Level = (byte)r.GetInt32(3),
								Shop = (byte)r.GetInt32(4),
								Gold = r.GetInt32(5),
								Cash = r.GetInt32(6),
								Hit1 = r.GetInt32(7),
								Hit2 = r.GetInt32(8),
								Hit3 = r.GetInt32(9),
								Hit4 = r.GetInt32(10),
								CHit = r.GetInt32(11),
								Ap = r.GetInt32(12),
								Hp = r.GetInt32(13),
								MaxCp = r.GetInt32(14),
								Power = r.GetInt32(15)
							});
						}
					}
					finally
					{
						if (r != null)
						{
							await r.DisposeAsync();
						}
					}
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadItemDefsAsync: {0}", ex.Message);
		}
		return list;
	}

	public async Task AddCharacterResultAsync(int characterId, int win, int lose, int draw, long exp)
	{
		_ = 3;
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			try
			{
				await c.OpenAsync();
				MySqlCommand cmd = new MySqlCommand("UPDATE characterinfo SET win=win+@w, lose=lose+@l, draw=draw+@d, exp=exp+@e WHERE id=@id", c);
				try
				{
					cmd.Parameters.AddWithValue("@w", win);
					cmd.Parameters.AddWithValue("@l", lose);
					cmd.Parameters.AddWithValue("@d", draw);
					cmd.Parameters.AddWithValue("@e", exp);
					cmd.Parameters.AddWithValue("@id", characterId);
					await cmd.ExecuteNonQueryAsync();
					Log.Debug("db", "AddCharacterResult: char={0} w/l/d=+{1}/+{2}/+{3} exp=+{4}", characterId, win, lose, draw, exp);
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "AddCharacterResultAsync({0}): {1}", characterId, ex.Message);
		}
	}

	public async Task<byte[]> LoadStageRanksAsync(int characterId)
	{
		byte[] arr = new byte[101];
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			try
			{
				await c.OpenAsync();
				MySqlCommand cmd = new MySqlCommand("SELECT stage,`rank` FROM userstageinfo WHERE characterid=@cid", c);
				try
				{
					cmd.Parameters.AddWithValue("@cid", characterId);
					MySqlDataReader r = await cmd.ExecuteReaderAsync();
					try
					{
						while (await r.ReadAsync())
						{
							int @byte = r.GetByte(0);
							if (@byte >= 1 && @byte < arr.Length)
							{
								arr[@byte] = (byte)Math.Clamp(r.GetInt32(1), 0, 255);
							}
						}
					}
					finally
					{
						if (r != null)
						{
							await r.DisposeAsync();
						}
					}
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadStageRanksAsync({0}): {1}", characterId, ex.Message);
		}
		return arr;
	}

	public async Task<Dictionary<(byte Cls, byte Level), int>> LoadLevelCurveAsync()
	{
		Dictionary<(byte, byte), int> map = new Dictionary<(byte, byte), int>();
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			try
			{
				await c.OpenAsync();
				MySqlCommand cmd = new MySqlCommand("SELECT Class, level, exp FROM classlevelinfo", c);
				try
				{
					MySqlDataReader r = await cmd.ExecuteReaderAsync();
					try
					{
						while (await r.ReadAsync())
						{
							map[((byte)r.GetInt16(0), (byte)r.GetInt16(1))] = r.GetInt32(2);
						}
					}
					finally
					{
						if (r != null)
						{
							await r.DisposeAsync();
						}
					}
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadLevelCurveAsync: {0}", ex.Message);
		}
		return map;
	}

	public async Task UpdateCharacterLevelAsync(int characterId, byte level, ushort levelPoint)
	{
		_ = 3;
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			try
			{
				await c.OpenAsync();
				MySqlCommand cmd = new MySqlCommand("UPDATE characterinfo SET level=@lv, levelpoint=@lp WHERE id=@id", c);
				try
				{
					cmd.Parameters.AddWithValue("@lv", level);
					cmd.Parameters.AddWithValue("@lp", levelPoint);
					cmd.Parameters.AddWithValue("@id", characterId);
					await cmd.ExecuteNonQueryAsync();
					Log.Ok("db", "UpdateCharacterLevel: char={0} level={1} levelpoint={2}", characterId, level, levelPoint);
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "UpdateCharacterLevelAsync({0}): {1}", characterId, ex.Message);
		}
	}

	private static CharacterInfo MapCharacter(DbDataReader r)
	{
		return new CharacterInfo
		{
			Id = r.GetInt32(0),
			UserId = r.GetInt32(1),
			Name = r.GetString(2),
			Used = (r.GetInt32(3) != 0),
			Auth = (byte)r.GetInt32(4),
			Class = (byte)r.GetInt32(5),
			Level = (byte)r.GetInt32(6),
			Win = r.GetInt32(7),
			Lose = r.GetInt32(8),
			Draw = r.GetInt32(9),
			Exp = r.GetInt32(10),
			LevelPoint = (ushort)r.GetInt32(11),
			Slot = (byte)r.GetInt32(12),
			Hit1 = (byte)r.GetInt32(13),
			Hit2 = (byte)r.GetInt32(14),
			Hit3 = (byte)r.GetInt32(15),
			Hit4 = (byte)r.GetInt32(16),
			Chit = (byte)r.GetInt32(17),
			Hp = (byte)r.GetInt32(18),
			Ap = (byte)r.GetInt32(19),
			AttackSpeed = (byte)r.GetInt32(20),
			Speed = (byte)r.GetInt32(21),
			Maxcp = (byte)r.GetInt32(22),
			RankGrade = checked((byte)r.GetInt32(23)),
			TotalRank = r.GetInt32(24),
			ClassRank = r.GetInt32(25),
			PotionSlots = checked((byte)r.GetInt32(26)),
			StatExtensionExpiry = checked((uint)Convert.ToInt64(r.GetValue(27))),
			Effects = MapTimedEffects(r, 28),
			Advance = checked((byte)r.GetInt32(34)),
			StatBuff = checked((ushort)r.GetInt32(35)),
			StatBuffExpiry = checked((uint)Convert.ToInt64(r.GetValue(36)))
		};
	}

	public async Task<CharacterInfo?> LoadActiveCharacterAsync(int userId)
	{
		_ = 6;
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			CharacterInfo result;
			try
			{
				await c.OpenAsync();
				await RevertExpiredStatBuffsAsync(c, userId);
				MySqlCommand cmd = new MySqlCommand("SELECT " + CharSelectColumns + " FROM characterinfo WHERE userid=@u AND auth<>10 ORDER BY (name=(SELECT charname FROM usergameinfo WHERE id=@u)) DESC, slot ASC LIMIT 1", c);
				CharacterInfo characterInfo2;
				try
				{
					cmd.Parameters.AddWithValue("@u", userId);
					MySqlDataReader r = await cmd.ExecuteReaderAsync();
					CharacterInfo characterInfo;
					try
					{
						characterInfo = ((await r.ReadAsync()) ? MapCharacter(r) : null);
					}
					finally
					{
						if (r != null)
						{
							await r.DisposeAsync();
						}
					}
					characterInfo2 = characterInfo;
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
				result = characterInfo2;
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadActiveCharacterAsync({0}): {1}", userId, ex.Message);
			return null;
		}
	}

	public async Task<List<CharacterInfo>> LoadCharactersAsync(int userId)
	{
		List<CharacterInfo> list = new List<CharacterInfo>();
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			try
			{
				await c.OpenAsync();
				await RevertExpiredStatBuffsAsync(c, userId);
				MySqlCommand cmd = new MySqlCommand("SELECT " + CharSelectColumns + " FROM characterinfo WHERE userid=@u AND auth<>10 ORDER BY slot ASC", c);
				try
				{
					cmd.Parameters.AddWithValue("@u", userId);
					MySqlDataReader r = await cmd.ExecuteReaderAsync();
					try
					{
						while (await r.ReadAsync())
						{
							list.Add(MapCharacter(r));
						}
					}
					finally
					{
						if (r != null)
						{
							await r.DisposeAsync();
						}
					}
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadCharactersAsync({0}): {1}", userId, ex.Message);
		}
		return list;
	}

	public async Task<(CharacterInfo Character, uint CreatedUnix)?> LoadCharacterByNameAsync(string name)
	{
		_ = 5;
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			(CharacterInfo Character, uint CreatedUnix)? result;
			try
			{
				await c.OpenAsync();
				MySqlCommand cmd = new MySqlCommand("SELECT " + CharSelectColumns + ",IFNULL(UNIX_TIMESTAMP(createtime),0) FROM characterinfo WHERE name=@n AND auth<>10 LIMIT 1", c);
				(CharacterInfo Character, uint CreatedUnix)? tuple2;
				try
				{
					cmd.Parameters.AddWithValue("@n", name);
					MySqlDataReader r = await cmd.ExecuteReaderAsync();
					(CharacterInfo Character, uint CreatedUnix)? tuple;
					try
					{
						if (!(await r.ReadAsync()))
						{
							tuple = null;
						}
						else
						{
							long value = Convert.ToInt64(r.GetValue(37));
							tuple = (MapCharacter(r), (uint)Math.Clamp(value, 0L, 4294967295L));
						}
					}
					finally
					{
						if (r != null)
						{
							await r.DisposeAsync();
						}
					}
					tuple2 = tuple;
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
				result = tuple2;
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadCharacterByNameAsync({0}): {1}", name, ex.Message);
			return null;
		}
	}

	public async Task<BuddyNameChangeResult> ChangeBuddyNameAsync(int userId, string buddyName)
	{
		_ = 10;
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			BuddyNameChangeResult result;
			try
			{
				await c.OpenAsync();
				MySqlTransaction tx = await c.BeginTransactionAsync(IsolationLevel.Serializable);
				BuddyNameChangeResult buddyNameChangeResult2;
				try
				{
					MySqlCommand duplicate = new MySqlCommand("SELECT id FROM usergameinfo WHERE buddyname=@name AND id<>@id LIMIT 1 FOR UPDATE", c, tx);
					BuddyNameChangeResult buddyNameChangeResult;
					try
					{
						duplicate.Parameters.AddWithValue("@name", buddyName);
						duplicate.Parameters.AddWithValue("@id", userId);
						if (await duplicate.ExecuteScalarAsync() != null)
						{
							await tx.RollbackAsync();
							buddyNameChangeResult = BuddyNameChangeResult.Duplicate;
							goto IL_0386;
						}
					}
					finally
					{
						if (duplicate != null)
						{
							await duplicate.DisposeAsync();
						}
					}
					MySqlCommand update = new MySqlCommand("UPDATE usergameinfo SET buddyname=@name WHERE id=@id", c, tx);
					try
					{
						update.Parameters.AddWithValue("@name", buddyName);
						update.Parameters.AddWithValue("@id", userId);
						if (await update.ExecuteNonQueryAsync() == 0)
						{
							await tx.RollbackAsync();
							buddyNameChangeResult = BuddyNameChangeResult.NotFound;
						}
						else
						{
							await tx.CommitAsync();
							buddyNameChangeResult = BuddyNameChangeResult.Success;
						}
					}
					finally
					{
						if (update != null)
						{
							await update.DisposeAsync();
						}
					}
					buddyNameChangeResult2 = buddyNameChangeResult;
					goto end_IL_0182;
					IL_0386:
					buddyNameChangeResult2 = buddyNameChangeResult;
					end_IL_0182:;
				}
				finally
				{
					if (tx != null)
					{
						await tx.DisposeAsync();
					}
				}
				result = buddyNameChangeResult2;
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "ChangeBuddyNameAsync(user={0}): {1}", userId, ex.Message);
			return BuddyNameChangeResult.Failed;
		}
	}

	public async Task<bool> MarkTutorialClearAsync(int userId)
	{
		_ = 5;
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			bool result;
			try
			{
				await c.OpenAsync();
				MySqlCommand cmd = new MySqlCommand("UPDATE usergameinfo SET tutorial=1 WHERE id=@id", c);
				bool flag;
				try
				{
					cmd.Parameters.AddWithValue("@id", userId);
					if (await cmd.ExecuteNonQueryAsync() > 0)
					{
						flag = true;
					}
					else
					{
						MySqlCommand exists = new MySqlCommand("SELECT 1 FROM usergameinfo WHERE id=@id LIMIT 1", c);
						bool flag2;
						try
						{
							exists.Parameters.AddWithValue("@id", userId);
							flag2 = await exists.ExecuteScalarAsync() != null;
						}
						finally
						{
							if (exists != null)
							{
								await exists.DisposeAsync();
							}
						}
						flag = flag2;
					}
				}
				finally
				{
					if (cmd != null)
					{
						await cmd.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "MarkTutorialClearAsync(user={0}): {1}", userId, ex.Message);
			return false;
		}
	}

	public async Task<CharacterDeleteOutcome> DeleteCharacterAsync(int userId, int characterId, string deleteKey)
	{
		_ = 11;
		try
		{
			MySqlConnection c = new MySqlConnection(_conn);
			CharacterDeleteOutcome result;
			try
			{
				await c.OpenAsync();
				MySqlTransaction tx = await c.BeginTransactionAsync(IsolationLevel.Serializable);
				CharacterDeleteOutcome characterDeleteOutcome;
				try
				{
					CharacterDeleteRow characterDeleteRow = await LoadCharacterDeleteRowAsync(c, tx, userId, characterId);
					if (characterDeleteRow == null)
					{
						await tx.RollbackAsync();
						characterDeleteOutcome = new CharacterDeleteOutcome(CharacterDeleteResult.NotFound);
					}
					else
					{
						CharacterDeleteTarget target = new CharacterDeleteTarget(userId, characterId, characterDeleteRow);
						CharacterDeleteContext context = new CharacterDeleteContext(characterDeleteRow.Level, characterDeleteRow.Used, characterDeleteRow.AgeDays, string.Equals(characterDeleteRow.Name, characterDeleteRow.ActiveName, StringComparison.OrdinalIgnoreCase), characterDeleteRow.KeyIsRecent, characterDeleteRow.StoredKey);
						CharacterDeleteDecision decision = CharacterDeletePolicy.Evaluate(context, deleteKey);
						if (decision.Action == CharacterDeleteAction.Reject)
						{
							await tx.RollbackAsync();
							characterDeleteOutcome = new CharacterDeleteOutcome(decision.Result);
						}
						else if (decision.Action == CharacterDeleteAction.IssueKey)
						{
							characterDeleteOutcome = await IssueCharacterDeleteKeyAsync(c, tx, target);
						}
						else
						{
							if (decision.Action != CharacterDeleteAction.HardDelete)
							{
								await SoftDeleteCharacterAsync(c, tx, target);
							}
							else
							{
								await HardDeleteCharacterAsync(c, tx, target);
							}
							await InsertCharacterDeleteLogAsync(c, tx, target, (decision.Action != CharacterDeleteAction.HardDelete) ? ((byte)1) : ((byte)0));
							await tx.CommitAsync();
							characterDeleteOutcome = new CharacterDeleteOutcome(CharacterDeleteResult.Success);
						}
					}
				}
				finally
				{
					if (tx != null)
					{
						await tx.DisposeAsync();
					}
				}
				result = characterDeleteOutcome;
			}
			finally
			{
				if (c != null)
				{
					await c.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "DeleteCharacterAsync(user={0}, char={1}): {2}", userId, characterId, ex.Message);
			return new CharacterDeleteOutcome(CharacterDeleteResult.Failed);
		}
	}

	public async Task<bool> RevokeCharacterDeleteKeyAsync(int userId, int characterId, string expectedKey)
	{
		if (userId <= 0 || characterId <= 0 || expectedKey.Length == 0)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("UPDATE characterinfo SET deletekey='',changetime=DATE_SUB(NOW(),INTERVAL 2 HOUR) WHERE userid=@u AND id=@id AND auth<>10 AND deletekey=@key", connection);
				bool flag;
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					command.Parameters.AddWithValue("@id", characterId);
					command.Parameters.AddWithValue("@key", expectedKey);
					flag = await command.ExecuteNonQueryAsync() == 1;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "RevokeCharacterDeleteKeyAsync(user={0}, char={1}): {2}", userId, characterId, ex.Message);
			return false;
		}
	}

	private static async Task<CharacterDeleteRow?> LoadCharacterDeleteRowAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int characterId)
	{
		MySqlCommand command = new MySqlCommand("SELECT c.name,c.level,c.used,TO_DAYS(NOW())-IFNULL(TO_DAYS(c.createtime),0),g.charname,g.name,c.deletekey,(SUBDATE(NOW(),INTERVAL 1 HOUR)<c.changetime) FROM characterinfo c JOIN usergameinfo g ON g.id=c.userid WHERE c.userid=@u AND c.id=@id AND c.auth<>10 LIMIT 1 FOR UPDATE", connection, transaction);
		CharacterDeleteRow result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			command.Parameters.AddWithValue("@id", characterId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			CharacterDeleteRow characterDeleteRow;
			try
			{
				characterDeleteRow = ((await reader.ReadAsync()) ? new CharacterDeleteRow(reader.GetString(0), reader.GetByte(1), reader.GetBoolean(2), (!reader.IsDBNull(3)) ? reader.GetInt32(3) : 0, reader.GetString(4), reader.GetString(5), reader.GetString(6), reader.GetBoolean(7)) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = characterDeleteRow;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private async Task<CharacterDeleteOutcome> IssueCharacterDeleteKeyAsync(MySqlConnection connection, MySqlTransaction transaction, CharacterDeleteTarget target)
	{
		string email = await FindCharacterDeleteEmailAsync(target.Row.AccountName);
		if (email.Length == 0)
		{
			await transaction.RollbackAsync();
			return new CharacterDeleteOutcome(CharacterDeleteResult.InvalidEmail);
		}
		string key = CreateCharacterDeleteKey();
		MySqlCommand update = new MySqlCommand("UPDATE characterinfo SET deletekey=@key,changetime=NOW() WHERE userid=@u AND id=@id AND auth<>10", connection, transaction);
		CharacterDeleteOutcome result;
		try
		{
			update.Parameters.AddWithValue("@key", key);
			update.Parameters.AddWithValue("@u", target.UserId);
			update.Parameters.AddWithValue("@id", target.CharacterId);
			if (await update.ExecuteNonQueryAsync() != 1)
			{
				await transaction.RollbackAsync();
				result = new CharacterDeleteOutcome(CharacterDeleteResult.NotFound);
			}
			else
			{
				await transaction.CommitAsync();
				result = new CharacterDeleteOutcome(CharacterDeleteResult.DeleteKeySent, target.Row.AccountName, target.Row.Name, email, key);
			}
		}
		finally
		{
			if (update != null)
			{
				await update.DisposeAsync();
			}
		}
		return result;
	}

	private async Task<string> FindCharacterDeleteEmailAsync(string accountName)
	{
		MySqlConnection connection = new MySqlConnection(_userConn);
		string result;
		try
		{
			await connection.OpenAsync();
			MySqlCommand command = new MySqlCommand("SELECT e_mail FROM user WHERE id=@account AND e_mail LIKE '%@%' LIMIT 1", connection);
			string text;
			try
			{
				command.Parameters.AddWithValue("@account", accountName);
				text = Convert.ToString(await command.ExecuteScalarAsync())?.Trim() ?? "";
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
			result = text;
		}
		finally
		{
			if (connection != null)
			{
				await connection.DisposeAsync();
			}
		}
		return result;
	}

	private static string CreateCharacterDeleteKey()
	{
		Span<char> span = stackalloc char[10];
		for (int i = 0; i < span.Length; i++)
		{
			span[i] = "0123456789ABab"[RandomNumberGenerator.GetInt32("0123456789ABab".Length)];
		}
		return new string(span);
	}

	private static async Task HardDeleteCharacterAsync(MySqlConnection connection, MySqlTransaction transaction, CharacterDeleteTarget target)
	{
		string[] array = new string[3] { "DELETE FROM useriteminfo WHERE characterid=@id", "DELETE FROM userstageinfo WHERE characterid=@id", "DELETE FROM characterinfo WHERE userid=@u AND id=@id" };
		foreach (string commandText in array)
		{
			MySqlCommand command = new MySqlCommand(commandText, connection, transaction);
			try
			{
				command.Parameters.AddWithValue("@u", target.UserId);
				command.Parameters.AddWithValue("@id", target.CharacterId);
				await command.ExecuteNonQueryAsync();
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
		}
	}

	private static async Task SoftDeleteCharacterAsync(MySqlConnection connection, MySqlTransaction transaction, CharacterDeleteTarget target)
	{
		MySqlCommand command = new MySqlCommand("UPDATE characterinfo SET auth=10,changetime=NOW() WHERE userid=@u AND id=@id", connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@u", target.UserId);
			command.Parameters.AddWithValue("@id", target.CharacterId);
			if (await command.ExecuteNonQueryAsync() != 1)
			{
				throw new InvalidOperationException("personaje desapareceu durante soft-delete");
			}
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private static async Task InsertCharacterDeleteLogAsync(MySqlConnection connection, MySqlTransaction transaction, CharacterDeleteTarget target, byte mode)
	{
		MySqlCommand command = new MySqlCommand("INSERT INTO logdeletecharacter(userid,charname,deletetime,level,mode) VALUES(@u,@name,NOW(6),@level,@mode)", connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@u", target.UserId);
			command.Parameters.AddWithValue("@name", target.Row.Name);
			command.Parameters.AddWithValue("@level", target.Row.Level);
			command.Parameters.AddWithValue("@mode", mode);
			await command.ExecuteNonQueryAsync();
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private static async Task InsertDevelopPresentAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, DevelopRecipe recipe)
	{
		MySqlCommand insert = new MySqlCommand("INSERT INTO pendingpresents(present_id,user_id,added_time,level,limittime,periodstart,exp,sender_char,note,posted) VALUES(@item,@u,NOW(),@level,IF(@minutes>0,((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))+@minutes,0),IF(@minutes>0,((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())),0),0,'Develop','Develop Item',1)", connection, transaction);
		try
		{
			insert.Parameters.AddWithValue("@item", recipe.ItemId);
			insert.Parameters.AddWithValue("@u", userId);
			insert.Parameters.AddWithValue("@level", (recipe.Level > 0) ? recipe.Level : RecordLevel925.InitialLevel(recipe.ItemId));
			insert.Parameters.AddWithValue("@minutes", recipe.LimitHours * 60);
			await insert.ExecuteNonQueryAsync();
			await ExecuteCountAsync(connection, transaction, "INSERT INTO logpresent(pending_id,present_id,sender_id,user_id,present_time) VALUES(@pending,@item,@u,@u,NOW())", ("@pending", insert.LastInsertedId), ("@item", recipe.ItemId), ("@u", userId));
		}
		finally
		{
			if (insert != null)
			{
				await insert.DisposeAsync();
			}
		}
	}

	private static async Task EnsureDyeSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "ALTER TABLE useriteminfo ADD COLUMN IF NOT EXISTS dyecolor INT UNSIGNED NOT NULL DEFAULT 0");
	}

	public async Task<bool> DyeEquippedItemAsync(int userId, int characterId, int garmentRowId, int garmentItemId, StorageItem dye, uint color)
	{
		if (userId <= 0 || characterId <= 0 || garmentRowId <= 0 || dye.Id <= 0 || dye.Id == garmentRowId)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool flag;
				try
				{
					if (!(await AllLiveAsync(connection, transaction, userId, dye)))
					{
						await transaction.RollbackAsync();
						flag = false;
					}
					else if (await ExecuteCountAsync(connection, transaction, "UPDATE useriteminfo SET dyecolor=@color WHERE id=@row AND userid=@u AND characterid=@c AND itemid=@item", ("@color", color), ("@row", garmentRowId), ("@u", userId), ("@c", characterId), ("@item", garmentItemId)) != 1)
					{
						await transaction.RollbackAsync();
						flag = false;
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, dye.Id, userId);
						await transaction.CommitAsync();
						Log.Ok("shop", "tinte: user={0} prenda fila={1} color=0x{2:X8} tinte fila={3} ({4})", userId, garmentRowId, color, dye.Id, dye.ItemId);
						flag = true;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "DyeEquippedItemAsync(user={0}, prenda={1}): {2}", userId, garmentRowId, ex.Message);
			return false;
		}
	}

	private static async Task<long> WriteEconomyLedgerAsync(MySqlConnection connection, MySqlTransaction transaction, EconomyLedgerEntry entry)
	{
		string commandText = (entry.Cash ? "INSERT INTO logbuycashitem(userid,itemid,price,cash_prev,cash_cur,createtime,coupon_log_id) VALUES(@u,@item,@amount,@prev,@cur,NOW(),@coupon)" : "INSERT INTO loguseritem(userid,characterid,itemid,gold,kind,processtime,gold_prev,gold_cur,level,exp,coupon_log_id) VALUES(@u,@char,@item,@amount,@kind,NOW(),@prev,@cur,@level,@exp,@coupon)");
		MySqlCommand command = new MySqlCommand(commandText, connection, transaction);
		long lastInsertedId;
		try
		{
			command.Parameters.AddWithValue("@u", entry.UserId);
			command.Parameters.AddWithValue("@item", entry.ItemId);
			command.Parameters.AddWithValue("@amount", entry.Amount);
			command.Parameters.AddWithValue("@prev", entry.PreviousBalance);
			command.Parameters.AddWithValue("@cur", entry.CurrentBalance);
			command.Parameters.AddWithValue("@coupon", entry.CouponLogId);
			if (!entry.Cash)
			{
				command.Parameters.AddWithValue("@char", entry.CharacterId);
				command.Parameters.AddWithValue("@kind", (byte)entry.Kind);
				command.Parameters.AddWithValue("@level", entry.Level);
				command.Parameters.AddWithValue("@exp", entry.Experience);
			}
			if (await command.ExecuteNonQueryAsync() != 1)
			{
				throw new InvalidOperationException("Error al guardar ledger de economia.");
			}
			lastInsertedId = command.LastInsertedId;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return lastInsertedId;
	}

	private static async Task EnsureEnchantLedgerSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "ALTER TABLE enchant_config ADD COLUMN IF NOT EXISTS config_version INT NOT NULL DEFAULT 1");
		await Exec(connection, "ALTER TABLE enchant_config ADD COLUMN IF NOT EXISTS original_outcomes TINYINT(1) NOT NULL DEFAULT 1");
		await Exec(connection, "UPDATE enchant_catalyzer SET base_success=CASE catalyzer_id WHEN 13001 THEN 0.700 WHEN 13002 THEN 0.850 WHEN 13003 THEN 0.900 WHEN 13004 THEN 0.750 WHEN 13005 THEN 0.950 ELSE base_success END,decay=CASE catalyzer_id WHEN 13001 THEN 0.060 WHEN 13002 THEN 0.060 WHEN 13003 THEN 0.050 WHEN 13004 THEN 0.040 WHEN 13005 THEN 0.030 ELSE decay END WHERE catalyzer_id BETWEEN 13001 AND 13005 AND (SELECT config_version FROM enchant_config WHERE id=1)<2");
		await Exec(connection, "UPDATE enchant_config SET original_outcomes=1,config_version=2 WHERE id=1 AND config_version<2");
		await Exec(connection, "UPDATE enchant_catalyzer SET level_cap=14 WHERE catalyzer_id=13001 AND level_cap=4 AND (SELECT config_version FROM enchant_config WHERE id=1)<3");
		await Exec(connection, "UPDATE enchant_config SET config_version=3 WHERE id=1 AND config_version<3");
		await Exec(connection, "UPDATE enchant_catalyzer SET name=CASE catalyzer_id WHEN 13004 THEN 'Ereutel' ELSE 'Core' END WHERE (catalyzer_id=13004 AND name='test+1') OR (catalyzer_id=13005 AND name='test+2')");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS enchant_high_level (level TINYINT NOT NULL PRIMARY KEY,success DECIMAL(4,3) NOT NULL) ENGINE=InnoDB");
		await Exec(connection, "INSERT IGNORE INTO enchant_high_level (level,success) VALUES (15,0.020),(16,0.015),(17,0.010),(18,0.007),(19,0.005)");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS logenchant (id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,operation_id CHAR(36) NOT NULL UNIQUE,userid INT NOT NULL,target_row_id INT NOT NULL,target_item_id INT NOT NULL,level_prev TINYINT NOT NULL,level_cur TINYINT NOT NULL,catalyst_row_id INT NOT NULL,material_row_ids VARCHAR(64) NOT NULL,result TINYINT NOT NULL,chance DECIMAL(8,7) NOT NULL,config_version INT NOT NULL,createtime DATETIME NOT NULL) ENGINE=InnoDB");
	}

	public async Task<uint[]?> LoadEnchantSerialsAsync(EnchantSelection selection)
	{
		EnchantItemRef[] items = SelectionItems(selection);
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			uint[] result;
			try
			{
				await connection.OpenAsync();
				Dictionary<int, LockedEnchantItem> rows = await LoadEnchantRowsAsync(connection, null, selection.UserId, items, forUpdate: false);
				string text = SelectionMismatch(selection, rows);
				if (text != null)
				{
					Log.Warn("enchant", "user={0} rechazado: {1}", selection.UserId, text);
					result = null;
				}
				else
				{
					result = items.Select((EnchantItemRef item) => checked((uint)rows[item.RowId].Serial)).ToArray();
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("enchant", "preview user={0}: {1}", selection.UserId, ex.Message);
			return null;
		}
	}

	public async Task<EnchantCommitResult> CommitEnchantAsync(PendingEnchant pending)
	{
		EnchantSelection selection = pending.Selection;
		EnchantItemRef[] items = SelectionItems(selection);
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			EnchantCommitResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				EnchantCommitResult enchantCommitResult;
				try
				{
					if (!SelectionMatches(selection, await LoadEnchantRowsAsync(connection, transaction, selection.UserId, items, forUpdate: true)))
					{
						enchantCommitResult = new EnchantCommitResult(Success: false);
					}
					else
					{
						int updated = await UpdateEnchantTargetAsync(connection, transaction, pending);
						int num = await DeleteEnchantInputsAsync(connection, transaction, selection);
						if (updated != 1 || num != items.Length - 1)
						{
							enchantCommitResult = new EnchantCommitResult(Success: false);
						}
						else
						{
							await InsertEnchantLedgerAsync(connection, transaction, pending);
							await transaction.CommitAsync();
							enchantCommitResult = new EnchantCommitResult(Success: true, pending.NewLevel);
						}
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = enchantCommitResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (MySqlException ex) when (ex.Number == 1062)
		{
			return await LoadCommittedEnchantAsync(pending.OperationId);
		}
		catch (Exception ex2)
		{
			Log.Error("enchant", "commit user={0} op={1}: {2}", selection.UserId, pending.OperationId, ex2.Message);
			return new EnchantCommitResult(Success: false);
		}
	}

	private static EnchantItemRef[] SelectionItems(EnchantSelection selection)
	{
		EnchantItemRef target = selection.Target;
		EnchantItemRef catalyst = selection.Catalyst;
		IReadOnlyList<EnchantItemRef> materials = selection.Materials;
		int num = 0;
		EnchantItemRef[] array = new EnchantItemRef[2 + materials.Count];
		array[num] = target;
		num++;
		array[num] = catalyst;
		num++;
		foreach (EnchantItemRef item in materials)
		{
			array[num] = item;
			num++;
		}
		return array;
	}

	private static async Task<Dictionary<int, LockedEnchantItem>> LoadEnchantRowsAsync(MySqlConnection connection, MySqlTransaction? transaction, int userId, IReadOnlyList<EnchantItemRef> items, bool forUpdate)
	{
		string text = string.Join(",", items.Select((EnchantItemRef _, int i) => "@id" + i));
		string commandText = "SELECT id,itemid,item_sn,level,slot,characterid FROM useriteminfo WHERE userid=@u AND id IN (" + text + ") AND (limittime=0 OR limittime>=((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())))" + (forUpdate ? " FOR UPDATE" : "");
		MySqlCommand command = new MySqlCommand(commandText, connection, transaction);
		Dictionary<int, LockedEnchantItem> result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			for (int j = 0; j < items.Count; j++)
			{
				command.Parameters.AddWithValue("@id" + j, items[j].RowId);
			}
			Dictionary<int, LockedEnchantItem> rows = new Dictionary<int, LockedEnchantItem>();
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			Dictionary<int, LockedEnchantItem> dictionary;
			try
			{
				while (await reader.ReadAsync())
				{
					LockedEnchantItem lockedEnchantItem = new LockedEnchantItem(reader.GetInt32(0), reader.GetInt32(1), reader.GetInt32(2), reader.GetInt32(3), reader.GetInt32(4), reader.GetInt32(5));
					rows[lockedEnchantItem.RowId] = lockedEnchantItem;
				}
				dictionary = rows;
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = dictionary;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static bool SelectionMatches(EnchantSelection selection, IReadOnlyDictionary<int, LockedEnchantItem> rows)
	{
		return SelectionMismatch(selection, rows) == null;
	}

	private static string? SelectionMismatch(EnchantSelection selection, IReadOnlyDictionary<int, LockedEnchantItem> rows)
	{
		EnchantItemRef[] array = SelectionItems(selection);
		foreach (EnchantItemRef enchantItemRef in array)
		{
			if (!rows.TryGetValue(enchantItemRef.RowId, out LockedEnchantItem value))
			{
				return $"objeto {enchantItemRef.ItemId} (fila {enchantItemRef.RowId}) vencido o fuera del almacén";
			}
			if (value.ItemId != enchantItemRef.ItemId || value.Slot != enchantItemRef.Slot)
			{
				return $"fila {enchantItemRef.RowId}: BD objeto {value.ItemId} casilla {value.Slot}, sesión objeto {enchantItemRef.ItemId} casilla {enchantItemRef.Slot}";
			}
			if (value.CharacterId != 0)
			{
				return $"objeto {enchantItemRef.ItemId} (fila {enchantItemRef.RowId}) equipado en el personaje {value.CharacterId}";
			}
		}
		int level = rows[selection.Target.RowId].Level;
		if (level != selection.TargetLevel)
		{
			return $"objeto {selection.Target.ItemId}: nivel BD {level}, sesión {selection.TargetLevel}";
		}
		return null;
	}

	private static async Task<int> UpdateEnchantTargetAsync(MySqlConnection connection, MySqlTransaction transaction, PendingEnchant pending)
	{
		EnchantSelection selection = pending.Selection;
		MySqlCommand command = new MySqlCommand("UPDATE useriteminfo SET level=@new,exp=GREATEST(exp,@exp) WHERE id=@id AND userid=@u AND characterid=0 AND level=@old", connection, transaction);
		int result;
		try
		{
			command.Parameters.AddWithValue("@new", pending.NewLevel);
			command.Parameters.AddWithValue("@exp", pending.MinExp.GetValueOrDefault());
			command.Parameters.AddWithValue("@old", selection.TargetLevel);
			command.Parameters.AddWithValue("@id", selection.Target.RowId);
			command.Parameters.AddWithValue("@u", selection.UserId);
			result = await command.ExecuteNonQueryAsync();
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<int> DeleteEnchantInputsAsync(MySqlConnection connection, MySqlTransaction transaction, EnchantSelection selection)
	{
		EnchantItemRef catalyst = selection.Catalyst;
		IReadOnlyList<EnchantItemRef> materials = selection.Materials;
		int num = 0;
		EnchantItemRef[] array = new EnchantItemRef[1 + materials.Count];
		array[num] = catalyst;
		num++;
		foreach (EnchantItemRef item in materials)
		{
			array[num] = item;
			num++;
		}
		EnchantItemRef[] array2 = array;
		string text = string.Join(",", array2.Select((EnchantItemRef _, int i) => "@input" + i));
		MySqlCommand command = new MySqlCommand("DELETE FROM useriteminfo WHERE userid=@u AND characterid=0 AND id IN (" + text + ")", connection, transaction);
		int result;
		try
		{
			command.Parameters.AddWithValue("@u", selection.UserId);
			for (int j = 0; j < array2.Length; j++)
			{
				command.Parameters.AddWithValue("@input" + j, array2[j].RowId);
			}
			result = await command.ExecuteNonQueryAsync();
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task InsertEnchantLedgerAsync(MySqlConnection connection, MySqlTransaction transaction, PendingEnchant pending)
	{
		EnchantSelection selection = pending.Selection;
		string value = string.Join(",", selection.Materials.Select((EnchantItemRef item) => item.RowId));
		MySqlCommand command = new MySqlCommand("INSERT INTO logenchant(operation_id,userid,target_row_id,target_item_id,level_prev,level_cur,catalyst_row_id,material_row_ids,result,chance,config_version,createtime) VALUES(@op,@u,@target,@item,@prev,@cur,@cat,@materials,@result,@chance,@version,NOW())", connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@op", pending.OperationId);
			command.Parameters.AddWithValue("@u", selection.UserId);
			command.Parameters.AddWithValue("@target", selection.Target.RowId);
			command.Parameters.AddWithValue("@item", selection.Target.ItemId);
			command.Parameters.AddWithValue("@prev", selection.TargetLevel);
			command.Parameters.AddWithValue("@cur", pending.NewLevel);
			command.Parameters.AddWithValue("@cat", selection.Catalyst.RowId);
			command.Parameters.AddWithValue("@materials", value);
			command.Parameters.AddWithValue("@result", pending.Result);
			command.Parameters.AddWithValue("@chance", pending.Chance);
			command.Parameters.AddWithValue("@version", pending.ConfigVersion);
			await command.ExecuteNonQueryAsync();
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private async Task<EnchantCommitResult> LoadCommittedEnchantAsync(string operationId)
	{
		MySqlConnection connection = new MySqlConnection(_conn);
		EnchantCommitResult result;
		try
		{
			await connection.OpenAsync();
			MySqlCommand command = new MySqlCommand("SELECT level_cur FROM logenchant WHERE operation_id=@op", connection);
			EnchantCommitResult enchantCommitResult;
			try
			{
				command.Parameters.AddWithValue("@op", operationId);
				object obj = await command.ExecuteScalarAsync();
				enchantCommitResult = ((obj == null) ? new EnchantCommitResult(Success: false) : new EnchantCommitResult(Success: true, Convert.ToInt32(obj)));
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
			result = enchantCommitResult;
		}
		finally
		{
			if (connection != null)
			{
				await connection.DisposeAsync();
			}
		}
		return result;
	}

	public async Task<uint> LoadEnchant20Async(int userId)
	{
		if (userId <= 0)
		{
			return 0u;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			uint result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT IF(enchant20>((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())),enchant20,0) FROM usergameinfo WHERE id=@u", connection);
				uint num;
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					object obj = await command.ExecuteScalarAsync();
					num = ((obj != null && !(obj is DBNull)) ? checked((uint)Convert.ToInt64(obj)) : 0u);
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "LoadEnchant20Async(user={0}): {1}", userId, ex.Message);
			return 0u;
		}
	}

	public async Task<ConsumeResult> UseEnchant20Async(int userId, StorageItem item, int minutes)
	{
		if (userId <= 0 || item.Id <= 0 || minutes <= 0)
		{
			return default(ConsumeResult);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ConsumeResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				ConsumeResult consumeResult;
				try
				{
					(long Current, long Now)? marker = null;
					MySqlCommand select = new MySqlCommand("SELECT enchant20,((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())) FROM usergameinfo WHERE id=@u FOR UPDATE", connection, transaction);
					try
					{
						select.Parameters.AddWithValue("@u", userId);
						MySqlDataReader reader = await select.ExecuteReaderAsync();
						try
						{
							if (await reader.ReadAsync())
							{
								marker = (Convert.ToInt64(reader.GetValue(0)), reader.GetInt64(1));
							}
						}
						finally
						{
							if (reader != null)
							{
								await reader.DisposeAsync();
							}
						}
					}
					finally
					{
						if (select != null)
						{
							await select.DisposeAsync();
						}
					}
					if (marker.HasValue)
					{
						var (current, now) = marker.GetValueOrDefault();
						if (!(await AllLiveAsync(connection, transaction, userId, item)))
						{
							await transaction.RollbackAsync();
							consumeResult = default(ConsumeResult);
						}
						else
						{
							uint expiry = checked((uint)TimedEffectRules.Extend(current, now, minutes));
							await DeleteInventoryItemAsync(connection, transaction, item.Id, userId);
							await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET enchant20=@expiry WHERE id=@u", ("@expiry", expiry), ("@u", userId));
							await transaction.CommitAsync();
							Log.Ok("shop", "+20 level Enchant usado: user={0} fila={1} vence={2}", userId, item.Id, expiry);
							consumeResult = new ConsumeResult(Success: true, expiry);
						}
					}
					else
					{
						await transaction.RollbackAsync();
						consumeResult = default(ConsumeResult);
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = consumeResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "UseEnchant20Async(user={0}, fila={1}): {2}", userId, item.Id, ex.Message);
			return default(ConsumeResult);
		}
	}

	public async Task<EntitlementPurchaseResult> PurchaseEntitlementAsync(int userId, string accountId, int characterId, InventoryEntitlement entitlement, CharacterPayment payment)
	{
		if (userId <= 0 || characterId <= 0 || string.IsNullOrWhiteSpace(accountId))
		{
			return new EntitlementPurchaseResult(EntitlementPurchaseStatus.Failed, 0, 0, 0);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			EntitlementPurchaseResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				EntitlementPurchaseResult entitlementPurchaseResult;
				try
				{
					int baseCost = InventoryEntitlementRules.Price(entitlement);
					PaymentResolution resolved = await ResolvePaymentAsync(connection, transaction, new PaymentQuoteRequest(userId, payment, baseCost, PayCash: true));
					if (resolved.FailureStatus != 0)
					{
						entitlementPurchaseResult = await RollbackEntitlementAsync(transaction, (EntitlementPurchaseStatus)resolved.FailureStatus);
					}
					else
					{
						EntitlementAccount account = await LoadEntitlementAccountAsync(connection, transaction, userId, accountId, characterId);
						if (account == null)
						{
							entitlementPurchaseResult = await RollbackEntitlementAsync(transaction, EntitlementPurchaseStatus.Failed);
						}
						else
						{
							byte current = ((entitlement == InventoryEntitlement.Bag) ? account.Bag : account.CharacterSlots);
							if (current >= InventoryEntitlementRules.Maximum(entitlement))
							{
								entitlementPurchaseResult = await RollbackEntitlementAsync(transaction, EntitlementPurchaseStatus.LimitReached, account);
							}
							else if (account.Cash < resolved.Cost)
							{
								entitlementPurchaseResult = await RollbackEntitlementAsync(transaction, EntitlementPurchaseStatus.InsufficientCash, account);
							}
							else
							{
								byte next = checked((byte)(current + 1));
								int nextCash = account.Cash - resolved.Cost;
								string value = ((entitlement == InventoryEntitlement.Bag) ? "bag" : "slot");
								int num = await ExecuteCountAsync(connection, transaction, $"UPDATE usergameinfo SET `{value}`=@next WHERE id=@u AND `{value}`=@current", ("@next", next), ("@u", userId), ("@current", current));
								if (num != 1)
								{
									throw new InvalidOperationException($"Expansao mudou durante a compra (atual={current}, proximo={next}, linhas={num}).");
								}
								await UpdateWalletAsync(connection, transaction, userId, accountId, gold: false, nextCash);
								int productId = InventoryEntitlementRules.ProductId(entitlement);
								long? num2 = await ConsumeCouponAsync(connection, transaction, userId, resolved, productId);
								await WriteEconomyLedgerAsync(connection, transaction, new EconomyLedgerEntry(userId, characterId, productId, resolved.Cost, account.Cash, nextCash, Cash: true, EconomyLedgerKind.Purchase, 0, 0L, num2?.ToString() ?? ""));
								int[] presents = await GrantRandomPresentAsync(connection, transaction, userId, account.CharacterClass, resolved.Cost, payment.UsesCoupon);
								await transaction.CommitAsync();
								entitlementPurchaseResult = new EntitlementPurchaseResult(EntitlementPurchaseStatus.Success, account.Gold, nextCash, next, resolved.CouponItemId, presents);
							}
						}
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = entitlementPurchaseResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "PurchaseEntitlementAsync(user={0}, type={1}): {2}", userId, entitlement, ex.Message);
			return new EntitlementPurchaseResult(EntitlementPurchaseStatus.Failed, 0, 0, 0);
		}
	}

	public async Task<PotionSlotPurchaseResult> PurchasePotionSlotAsync(int userId, string accountId, int characterId)
	{
		if (userId <= 0 || characterId <= 0 || string.IsNullOrWhiteSpace(accountId))
		{
			return new PotionSlotPurchaseResult(EntitlementPurchaseStatus.Failed, 0, 0, 0);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			PotionSlotPurchaseResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				PotionSlotPurchaseResult potionSlotPurchaseResult;
				try
				{
					PotionPurchaseAccount account = await LoadPotionPurchaseAccountAsync(connection, transaction, userId, accountId, characterId);
					if (account == null)
					{
						potionSlotPurchaseResult = await RollbackPotionSlotAsync(transaction, EntitlementPurchaseStatus.Failed);
					}
					else
					{
						int productId = InventoryEntitlementRules.PotionSlotProduct(account.PotionSlots);
						if (productId == 0)
						{
							potionSlotPurchaseResult = await RollbackPotionSlotAsync(transaction, EntitlementPurchaseStatus.LimitReached, account);
						}
						else
						{
							ItemOffer offer = await LoadItemOfferAsync(connection, transaction, productId);
							if (offer == null || offer.Price <= 0)
							{
								potionSlotPurchaseResult = await RollbackPotionSlotAsync(transaction, EntitlementPurchaseStatus.Failed, account);
							}
							else
							{
								int balance = (offer.PayCash ? account.Cash : account.Gold);
								if (balance < offer.Price)
								{
									potionSlotPurchaseResult = await RollbackPotionSlotAsync(transaction, EntitlementPurchaseStatus.InsufficientCash, account);
								}
								else
								{
									byte next = checked((byte)(account.PotionSlots + 1));
									if (await ExecuteCountAsync(connection, transaction, "UPDATE characterinfo SET potionslot=@next WHERE id=@char AND userid=@u AND potionslot=@current", ("@next", next), ("@char", characterId), ("@u", userId), ("@current", account.PotionSlots)) != 1)
									{
										throw new InvalidOperationException("Espacio para pociones cambió durante la compra.");
									}
									int nextBalance = balance - offer.Price;
									await UpdateWalletAsync(connection, transaction, userId, accountId, !offer.PayCash, nextBalance);
									await WriteEconomyLedgerAsync(connection, transaction, new EconomyLedgerEntry(userId, characterId, productId, offer.Price, balance, nextBalance, offer.PayCash, EconomyLedgerKind.Purchase, 0, 0L));
									int[] array = ((!offer.PayCash) ? Array.Empty<int>() : (await GrantRandomPresentAsync(connection, transaction, userId, account.CharacterClass, offer.Price, couponUsed: false)));
									int[] presents = array;
									await transaction.CommitAsync();
									potionSlotPurchaseResult = new PotionSlotPurchaseResult(EntitlementPurchaseStatus.Success, offer.PayCash ? account.Gold : nextBalance, offer.PayCash ? nextBalance : account.Cash, next, presents);
								}
							}
						}
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = potionSlotPurchaseResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "PurchasePotionSlotAsync(user={0}, char={1}): {2}", userId, characterId, ex.Message);
			return new PotionSlotPurchaseResult(EntitlementPurchaseStatus.Failed, 0, 0, 0);
		}
	}

	public async Task<StageRankClearResult> PurchaseStageRankClearAsync(int userId, string accountId, int characterId)
	{
		if (userId <= 0 || characterId <= 0 || string.IsNullOrWhiteSpace(accountId))
		{
			return new StageRankClearResult(StageEntitlementStatus.Failed);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			StageRankClearResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				StageRankClearResult stageRankClearResult;
				try
				{
					StagePurchaseAccount account = await LoadStagePurchaseAccountAsync(connection, transaction, userId, accountId, characterId);
					if (account == null)
					{
						stageRankClearResult = await RollbackStageRankClearAsync(transaction, StageEntitlementStatus.Failed);
					}
					else
					{
						int productId = InventoryEntitlementRules.StageRankClearProduct(account.Level);
						if (productId == 0)
						{
							stageRankClearResult = await RollbackStageRankClearAsync(transaction, StageEntitlementStatus.NotEligible, account);
						}
						else
						{
							ItemOffer offer = await LoadItemOfferAsync(connection, transaction, productId);
							if ((offer == null || !offer.PayCash || offer.Price <= 0) && productId != 10011)
							{
								productId = 10011;
								offer = await LoadItemOfferAsync(connection, transaction, productId);
							}
							if (offer == null || !offer.PayCash || offer.Price <= 0)
							{
								stageRankClearResult = await RollbackStageRankClearAsync(transaction, StageEntitlementStatus.Failed, account);
							}
							else if (account.Cash < offer.Price)
							{
								stageRankClearResult = await RollbackStageRankClearAsync(transaction, StageEntitlementStatus.InsufficientCash, account);
							}
							else
							{
								int nextCash = account.Cash - offer.Price;
								await ExecuteAsync(connection, transaction, "DELETE FROM userstageinfo WHERE characterid=@char", ("@char", characterId));
								await UpdateWalletAsync(connection, transaction, userId, accountId, gold: false, nextCash);
								await WriteEconomyLedgerAsync(connection, transaction, new EconomyLedgerEntry(userId, characterId, productId, offer.Price, account.Cash, nextCash, Cash: true, EconomyLedgerKind.Purchase, 0, 0L));
								int[] presents = await GrantRandomPresentAsync(connection, transaction, userId, account.CharacterClass, offer.Price, couponUsed: false);
								await transaction.CommitAsync();
								stageRankClearResult = new StageRankClearResult(StageEntitlementStatus.Success, account.Gold, nextCash, presents);
							}
						}
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = stageRankClearResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "PurchaseStageRankClearAsync(user={0}, char={1}): {2}", userId, characterId, ex.Message);
			return new StageRankClearResult(StageEntitlementStatus.Failed);
		}
	}

	private static async Task<EntitlementAccount?> LoadEntitlementAccountAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, string accountId, int characterId)
	{
		MySqlCommand command = new MySqlCommand("SELECT g.gold,IFNULL((ca.cash+ca.rcash),0),g.bag,GREATEST(IFNULL(g.slot,3),3),ch.class FROM usergameinfo g LEFT JOIN cash ca ON ca.id=@account JOIN characterinfo ch ON ch.id=@char AND ch.userid=g.id WHERE g.id=@u LIMIT 1 FOR UPDATE", connection, transaction);
		EntitlementAccount result;
		try
		{
			command.Parameters.AddWithValue("@account", accountId);
			command.Parameters.AddWithValue("@char", characterId);
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			EntitlementAccount entitlementAccount;
			try
			{
				entitlementAccount = ((await reader.ReadAsync()) ? checked(new EntitlementAccount(reader.GetInt32(0), reader.GetInt32(1), (byte)reader.GetInt32(2), (byte)reader.GetInt32(3), (byte)reader.GetInt32(4))) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = entitlementAccount;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<PotionPurchaseAccount?> LoadPotionPurchaseAccountAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, string accountId, int characterId)
	{
		MySqlCommand command = new MySqlCommand("SELECT g.gold,IFNULL((ca.cash+ca.rcash),0),ch.potionslot,ch.class FROM characterinfo ch JOIN usergameinfo g ON g.id=ch.userid LEFT JOIN cash ca ON ca.id=@account WHERE ch.id=@char AND ch.userid=@u LIMIT 1 FOR UPDATE", connection, transaction);
		PotionPurchaseAccount result;
		try
		{
			command.Parameters.AddWithValue("@account", accountId);
			command.Parameters.AddWithValue("@char", characterId);
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			PotionPurchaseAccount potionPurchaseAccount;
			try
			{
				potionPurchaseAccount = ((await reader.ReadAsync()) ? checked(new PotionPurchaseAccount(reader.GetInt32(0), reader.GetInt32(1), (byte)reader.GetInt32(2), (byte)reader.GetInt32(3))) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = potionPurchaseAccount;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<StagePurchaseAccount?> LoadStagePurchaseAccountAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, string accountId, int characterId)
	{
		MySqlCommand command = new MySqlCommand("SELECT g.gold,IFNULL((ca.cash+ca.rcash),0),ch.level,ch.class FROM characterinfo ch JOIN usergameinfo g ON g.id=ch.userid LEFT JOIN cash ca ON ca.id=@account WHERE ch.id=@char AND ch.userid=@u LIMIT 1 FOR UPDATE", connection, transaction);
		StagePurchaseAccount result;
		try
		{
			command.Parameters.AddWithValue("@account", accountId);
			command.Parameters.AddWithValue("@char", characterId);
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			StagePurchaseAccount stagePurchaseAccount;
			try
			{
				stagePurchaseAccount = ((await reader.ReadAsync()) ? checked(new StagePurchaseAccount(reader.GetInt32(0), reader.GetInt32(1), (byte)reader.GetInt32(2), (byte)reader.GetInt32(3))) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = stagePurchaseAccount;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<ItemOffer?> LoadItemOfferAsync(MySqlConnection connection, MySqlTransaction transaction, int productId)
	{
		MySqlCommand command = new MySqlCommand("SELECT shop,gold,cash FROM iteminfo WHERE id=@item LIMIT 1 FOR UPDATE", connection, transaction);
		ItemOffer result;
		try
		{
			command.Parameters.AddWithValue("@item", productId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			ItemOffer itemOffer;
			try
			{
				itemOffer = ((await reader.ReadAsync()) ? (reader.GetInt32(0) switch
				{
					1 => new ItemOffer(PayCash: false, reader.GetInt32(1)), 
					2 => new ItemOffer(PayCash: true, reader.GetInt32(2)), 
					_ => null, 
				}) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = itemOffer;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<int> ExecuteCountAsync(MySqlConnection connection, MySqlTransaction transaction, string sql, params (string Name, object Value)[] parameters)
	{
		MySqlCommand command = new MySqlCommand(sql, connection, transaction);
		int result;
		try
		{
			for (int i = 0; i < parameters.Length; i++)
			{
				(string, object) tuple = parameters[i];
				command.Parameters.AddWithValue(tuple.Item1, tuple.Item2);
			}
			result = await command.ExecuteNonQueryAsync();
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<EntitlementPurchaseResult> RollbackEntitlementAsync(MySqlTransaction transaction, EntitlementPurchaseStatus status, EntitlementAccount? account = null)
	{
		await transaction.RollbackAsync();
		return new EntitlementPurchaseResult(status, account?.Gold ?? 0, account?.Cash ?? 0, 0);
	}

	private static async Task<PotionSlotPurchaseResult> RollbackPotionSlotAsync(MySqlTransaction transaction, EntitlementPurchaseStatus status, PotionPurchaseAccount? account = null)
	{
		await transaction.RollbackAsync();
		return new PotionSlotPurchaseResult(status, account?.Gold ?? 0, account?.Cash ?? 0, account?.PotionSlots ?? 0);
	}

	private static async Task<StageRankClearResult> RollbackStageRankClearAsync(MySqlTransaction transaction, StageEntitlementStatus status, StagePurchaseAccount? account = null)
	{
		await transaction.RollbackAsync();
		return new StageRankClearResult(status, account?.Gold ?? 0, account?.Cash ?? 0);
	}

	private static async Task EnsureEventBlock2SchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "CREATE TABLE IF NOT EXISTS play_reward (userid INT NOT NULL PRIMARY KEY, day INT NOT NULL DEFAULT 0, played INT NOT NULL DEFAULT 0, given INT NOT NULL DEFAULT 0)");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS attendance (userid INT NOT NULL PRIMARY KEY, cycle VARCHAR(32) NOT NULL DEFAULT '', stamps INT NOT NULL DEFAULT 0, last_day INT NOT NULL DEFAULT 0)");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS special_discount_buy (userid INT NOT NULL PRIMARY KEY, day INT NOT NULL DEFAULT 0, bought INT NOT NULL DEFAULT 0)");
	}

	private static async Task<PlayRewardState> LockPlayRewardAsync(MySqlConnection connection, MySqlTransaction transaction, int userId)
	{
		await ExecuteAsync(connection, transaction, "INSERT IGNORE INTO play_reward(userid,day,played,given) VALUES(@u,0,0,0)", ("@u", userId));
		MySqlCommand command = new MySqlCommand("SELECT day,played,given FROM play_reward WHERE userid=@u FOR UPDATE", connection, transaction);
		PlayRewardState result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			PlayRewardState playRewardState;
			try
			{
				await reader.ReadAsync();
				playRewardState = new PlayRewardState(reader.GetInt32(0), reader.GetInt32(1), reader.GetInt32(2));
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = playRewardState;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	public async Task<PlayRewardState?> ReadPlayRewardAsync(int userId, int today)
	{
		if (userId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			PlayRewardState? result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT day,played,given FROM play_reward WHERE userid=@u", connection);
				PlayRewardState? playRewardState2;
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					PlayRewardState? playRewardState;
					try
					{
						PlayRewardState state = ((await reader.ReadAsync()) ? new PlayRewardState(reader.GetInt32(0), reader.GetInt32(1), reader.GetInt32(2)) : default(PlayRewardState));
						playRewardState = EventBlock2Rules.Today(state, today);
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
					playRewardState2 = playRewardState;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = playRewardState2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "ReadPlayRewardAsync(user={0}): {1}", userId, ex.Message);
			return null;
		}
	}

	public async Task<(PlayRewardState State, int Gift)?> AdvancePlayRewardAsync(int userId, PlayRewardConfig config, int today)
	{
		if (userId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			(PlayRewardState State, int Gift)? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				(PlayRewardState State, int Gift)? tuple2;
				try
				{
					(PlayRewardState, bool) tuple = EventBlock2Rules.Advance(await LockPlayRewardAsync(connection, transaction, userId), config, today);
					PlayRewardState state = tuple.Item1;
					int item = (tuple.Item2 ? EventBlock2Rules.PlayRewardGift(config, state.Given) : 0);
					if (item > 0)
					{
						await InsertPackagePresentAsync(connection, transaction, userId, item);
					}
					await ExecuteAsync(connection, transaction, "UPDATE play_reward SET day=@d,played=@p,given=@g WHERE userid=@u", ("@d", state.Day), ("@p", state.Played), ("@g", state.Given), ("@u", userId));
					await transaction.CommitAsync();
					tuple2 = (state, item);
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = tuple2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "AdvancePlayRewardAsync(user={0}): {1}", userId, ex.Message);
			return null;
		}
	}

	public async Task<(AttendanceState State, int Slot)?> StampAttendanceAsync(int userId, AttendanceConfig config, int today)
	{
		if (userId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			(AttendanceState State, int Slot)? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				(AttendanceState State, int Slot)? tuple2;
				try
				{
					await ExecuteAsync(connection, transaction, "INSERT IGNORE INTO attendance(userid,cycle,stamps,last_day) VALUES(@u,'',0,0)", ("@u", userId));
					MySqlCommand command = new MySqlCommand("SELECT cycle,stamps,last_day FROM attendance WHERE userid=@u FOR UPDATE", connection, transaction);
					AttendanceState state;
					try
					{
						command.Parameters.AddWithValue("@u", userId);
						MySqlDataReader reader = await command.ExecuteReaderAsync();
						try
						{
							await reader.ReadAsync();
							state = new AttendanceState(reader.GetString(0), reader.GetInt32(1), reader.GetInt32(2));
						}
						finally
						{
							if (reader != null)
							{
								await reader.DisposeAsync();
							}
						}
					}
					finally
					{
						if (command != null)
						{
							await command.DisposeAsync();
						}
					}
					(AttendanceState, int)? tuple = EventBlock2Rules.Stamp(state, config, today);
					if (tuple.HasValue)
					{
						(AttendanceState State, int Slot) stamp = tuple.GetValueOrDefault();
						int num = EventBlock2Rules.GiftFor(config, stamp.Slot);
						if (num > 0)
						{
							await InsertPackagePresentAsync(connection, transaction, userId, num);
						}
						await ExecuteAsync(connection, transaction, "UPDATE attendance SET cycle=@c,stamps=@s,last_day=@d WHERE userid=@u", ("@c", stamp.State.Cycle), ("@s", stamp.State.Stamps), ("@d", stamp.State.LastDay), ("@u", userId));
						await transaction.CommitAsync();
						tuple2 = stamp;
					}
					else
					{
						await transaction.CommitAsync();
						tuple2 = (state, -1);
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = tuple2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "StampAttendanceAsync(user={0}): {1}", userId, ex.Message);
			return null;
		}
	}

	public async Task<long?> AddEventGoldAsync(int userId, int gold)
	{
		if (userId <= 0 || gold <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			long? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				long? num;
				try
				{
					MySqlCommand update = new MySqlCommand("UPDATE usergameinfo SET gold=gold+@g WHERE id=@u", connection, transaction);
					try
					{
						update.Parameters.AddWithValue("@g", gold);
						update.Parameters.AddWithValue("@u", userId);
						if (await update.ExecuteNonQueryAsync() != 1)
						{
							throw new InvalidOperationException("Cuenta no encontrada.");
						}
					}
					finally
					{
						if (update != null)
						{
							await update.DisposeAsync();
						}
					}
					update = new MySqlCommand("SELECT gold FROM usergameinfo WHERE id=@u", connection, transaction);
					long balance;
					try
					{
						update.Parameters.AddWithValue("@u", userId);
						balance = Convert.ToInt64(await update.ExecuteScalarAsync());
					}
					finally
					{
						if (update != null)
						{
							await update.DisposeAsync();
						}
					}
					await transaction.CommitAsync();
					num = balance;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "AddEventGoldAsync(user={0}, oro={1}): {2}", userId, gold, ex.Message);
			return null;
		}
	}

	public async Task<int?> SpecialDiscountBoughtAsync(int userId, int today)
	{
		if (userId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			int? result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT day,bought FROM special_discount_buy WHERE userid=@u", connection);
				int? num2;
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					int? num;
					try
					{
						num = ((await reader.ReadAsync() && reader.GetInt32(0) == today) ? reader.GetInt32(1) : 0);
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
					num2 = num;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = num2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "SpecialDiscountBoughtAsync(user={0}): {1}", userId, ex.Message);
			return null;
		}
	}

	public async Task<int?> ReserveSpecialDiscountAsync(int userId, int today, int limit, int delta)
	{
		if (userId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			int? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				int? num;
				try
				{
					await ExecuteAsync(connection, transaction, "INSERT IGNORE INTO special_discount_buy(userid,day,bought) VALUES(@u,0,0)", ("@u", userId));
					MySqlCommand command = new MySqlCommand("SELECT day,bought FROM special_discount_buy WHERE userid=@u FOR UPDATE", connection, transaction);
					int bought;
					try
					{
						command.Parameters.AddWithValue("@u", userId);
						MySqlDataReader reader = await command.ExecuteReaderAsync();
						try
						{
							await reader.ReadAsync();
							bought = ((reader.GetInt32(0) == today) ? reader.GetInt32(1) : 0);
						}
						finally
						{
							if (reader != null)
							{
								await reader.DisposeAsync();
							}
						}
					}
					finally
					{
						if (command != null)
						{
							await command.DisposeAsync();
						}
					}
					int next = Math.Max(0, bought + delta);
					if (delta > 0 && bought >= limit)
					{
						await transaction.CommitAsync();
						num = null;
					}
					else
					{
						await ExecuteAsync(connection, transaction, "UPDATE special_discount_buy SET day=@d,bought=@b WHERE userid=@u", ("@d", today), ("@b", next), ("@u", userId));
						await transaction.CommitAsync();
						num = next;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "ReserveSpecialDiscountAsync(user={0}): {1}", userId, ex.Message);
			return null;
		}
	}

	private static async Task EnsureEventBlock3SchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "CREATE TABLE IF NOT EXISTS cash_event_spend (event VARCHAR(16) NOT NULL, cycle VARCHAR(32) NOT NULL, userid INT NOT NULL, account VARCHAR(32) NOT NULL DEFAULT '', charname VARCHAR(32) NOT NULL DEFAULT '', spent BIGINT NOT NULL DEFAULT 0, reached DATETIME(3) NOT NULL, PRIMARY KEY(event,cycle,userid))");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS cash_return_settled (cycle VARCHAR(32) NOT NULL PRIMARY KEY, settled_at DATETIME NOT NULL)");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS cash_return_winner (cycle VARCHAR(32) NOT NULL, place INT NOT NULL, userid INT NOT NULL, account VARCHAR(32) NOT NULL DEFAULT '', charname VARCHAR(32) NOT NULL DEFAULT '', spent BIGINT NOT NULL DEFAULT 0, refund INT NOT NULL DEFAULT 0, PRIMARY KEY(cycle,place))");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS nth_purchase (cycle VARCHAR(32) NOT NULL PRIMARY KEY, count BIGINT NOT NULL DEFAULT 0)");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS premium_pack (userid INT NOT NULL, pack_id INT NOT NULL, ends DATETIME NOT NULL, last_day INT NOT NULL DEFAULT 0, PRIMARY KEY(userid,pack_id))");
	}

	private static async Task<long> AddSpendAsync(MySqlConnection connection, MySqlTransaction transaction, string key, string cycle, int userId, string account, string name, long amount)
	{
		await ExecuteAsync(connection, transaction, "INSERT IGNORE INTO cash_event_spend(event,cycle,userid,account,charname,spent,reached) VALUES(@e,@c,@u,@a,@n,0,NOW(3))", ("@e", key), ("@c", cycle), ("@u", userId), ("@a", account), ("@n", name));
		MySqlCommand command = new MySqlCommand("SELECT spent FROM cash_event_spend WHERE event=@e AND cycle=@c AND userid=@u FOR UPDATE", connection, transaction);
		long before;
		try
		{
			command.Parameters.AddWithValue("@e", key);
			command.Parameters.AddWithValue("@c", cycle);
			command.Parameters.AddWithValue("@u", userId);
			before = Convert.ToInt64((await command.ExecuteScalarAsync()) ?? ((object)0L));
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		await ExecuteAsync(connection, transaction, "UPDATE cash_event_spend SET spent=spent+@s,reached=NOW(3),account=@a,charname=@n WHERE event=@e AND cycle=@c AND userid=@u", ("@s", amount), ("@a", account), ("@n", name), ("@e", key), ("@c", cycle), ("@u", userId));
		return before;
	}

	public async Task<long?> AddCashReturnSpendAsync(string cycle, int userId, string account, string name, long amount)
	{
		if (userId <= 0 || amount <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			long? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				long? num;
				try
				{
					long before = await AddSpendAsync(connection, transaction, "devolucion", cycle, userId, account, name, amount);
					await transaction.CommitAsync();
					num = before + amount;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "AddCashReturnSpendAsync(user={0}, cash={1}): {2}", userId, amount, ex.Message);
			return null;
		}
	}

	public async Task<IReadOnlyList<int>?> AddCashSpendAsync(CashSpendConfig config, int userId, string account, string name, long amount)
	{
		if (userId <= 0 || amount <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			IReadOnlyList<int> result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				IReadOnlyList<int> readOnlyList;
				try
				{
					long num = await AddSpendAsync(connection, transaction, "consumo", config.Cycle, userId, account, name, amount);
					IReadOnlyList<int> gifts = EventBlock3Rules.GoalsReached(config, num, num + amount);
					foreach (int item in gifts)
					{
						await InsertPackagePresentAsync(connection, transaction, userId, item);
					}
					await transaction.CommitAsync();
					readOnlyList = gifts;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = readOnlyList;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "AddCashSpendAsync(user={0}, cash={1}): {2}", userId, amount, ex.Message);
			return null;
		}
	}

	public async Task<long?> CashReturnSpentAsync(string cycle, int userId)
	{
		if (userId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			long? result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT spent FROM cash_event_spend WHERE event=@e AND cycle=@c AND userid=@u", connection);
				long? num;
				try
				{
					command.Parameters.AddWithValue("@e", "devolucion");
					command.Parameters.AddWithValue("@c", cycle);
					command.Parameters.AddWithValue("@u", userId);
					num = Convert.ToInt64((await command.ExecuteScalarAsync()) ?? ((object)0L));
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "CashReturnSpentAsync(user={0}): {1}", userId, ex.Message);
			return null;
		}
	}

	private static async Task<List<(int UserId, string Account, string Name, long Spent)>> ReadReturnRankingAsync(MySqlConnection connection, MySqlTransaction? transaction, string cycle, int limit)
	{
		List<(int, string, string, long)> rows = new List<(int, string, string, long)>();
		MySqlCommand command = new MySqlCommand("SELECT userid,account,charname,spent FROM cash_event_spend WHERE event=@e AND cycle=@c AND spent>0 ORDER BY spent DESC, reached ASC, userid ASC LIMIT @n", connection, transaction);
		List<(int UserId, string Account, string Name, long Spent)> result;
		try
		{
			command.Parameters.AddWithValue("@e", "devolucion");
			command.Parameters.AddWithValue("@c", cycle);
			command.Parameters.AddWithValue("@n", limit);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			List<(int UserId, string Account, string Name, long Spent)> list;
			try
			{
				while (await reader.ReadAsync())
				{
					rows.Add((reader.GetInt32(0), reader.GetString(1), reader.GetString(2), reader.GetInt64(3)));
				}
				list = rows;
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = list;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	public async Task<IReadOnlyList<CashRankEntry>?> CashReturnRankingAsync(string cycle, int limit)
	{
		_ = 2;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			IReadOnlyList<CashRankEntry> result;
			try
			{
				await connection.OpenAsync();
				List<(int, string, string, long)> list = await ReadReturnRankingAsync(connection, null, cycle, limit);
				List<CashRankEntry> list2 = new List<CashRankEntry>(list.Count);
				for (int i = 0; i < list.Count; i++)
				{
					list2.Add(new CashRankEntry(i + 1, list[i].Item3));
				}
				result = list2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "CashReturnRankingAsync({0}): {1}", cycle, ex.Message);
			return null;
		}
	}

	public async Task<IReadOnlyList<CashReturnWinner>?> SettleCashReturnAsync(CashReturnConfig config)
	{
		_ = 9;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			IReadOnlyList<CashReturnWinner> result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				IReadOnlyList<CashReturnWinner> readOnlyList;
				try
				{
					if (await ExecuteCountAsync(connection, transaction, "INSERT IGNORE INTO cash_return_settled(cycle,settled_at) VALUES(@c,NOW())", ("@c", config.Cycle)) != 1)
					{
						await transaction.CommitAsync();
						readOnlyList = Array.Empty<CashReturnWinner>();
					}
					else
					{
						List<(int, string, string, long)> list = await ReadReturnRankingAsync(connection, transaction, config.Cycle, config.RefundPercents.Count);
						Dictionary<int, string> accounts = new Dictionary<int, string>();
						foreach (var item in list)
						{
							accounts[item.Item1] = item.Item2;
						}
						IReadOnlyList<CashReturnWinner> winners = EventBlock3Rules.Winners(config, list.ConvertAll(((int UserId, string Account, string Name, long Spent) row) => (UserId: row.UserId, Name: row.Name, Spent: row.Spent)));
						foreach (CashReturnWinner winner in winners)
						{
							string account = accounts[winner.UserId];
							if (winner.Refund > 0)
							{
								await ExecuteAsync(connection, transaction, "UPDATE cash SET cash=cash+@r WHERE id=@account", ("@r", winner.Refund), ("@account", account));
							}
							await ExecuteAsync(connection, transaction, "INSERT INTO cash_return_winner(cycle,place,userid,account,charname,spent,refund) VALUES(@c,@p,@u,@a,@n,@s,@r)", ("@c", config.Cycle), ("@p", winner.Place), ("@u", winner.UserId), ("@a", account), ("@n", winner.Name), ("@s", winner.Spent), ("@r", winner.Refund));
						}
						await transaction.CommitAsync();
						readOnlyList = winners;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = readOnlyList;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "SettleCashReturnAsync({0}): {1}", config.Cycle, ex.Message);
			return null;
		}
	}

	public async Task<IReadOnlyList<CashRankEntry>?> LastCashReturnWinnersAsync()
	{
		_ = 5;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			IReadOnlyList<CashRankEntry> result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT place,charname FROM cash_return_winner WHERE cycle=(SELECT cycle FROM cash_return_settled ORDER BY settled_at DESC, cycle DESC LIMIT 1) ORDER BY place", connection);
				IReadOnlyList<CashRankEntry> readOnlyList2;
				try
				{
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					IReadOnlyList<CashRankEntry> readOnlyList;
					try
					{
						List<CashRankEntry> entries = new List<CashRankEntry>();
						while (await reader.ReadAsync())
						{
							entries.Add(new CashRankEntry(reader.GetInt32(0), reader.GetString(1)));
						}
						readOnlyList = entries;
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
					readOnlyList2 = readOnlyList;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = readOnlyList2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "LastCashReturnWinnersAsync: {0}", ex.Message);
			return null;
		}
	}

	public async Task<(long Count, bool Won)?> CountNthPurchaseAsync(NthPurchaseConfig config, int userId)
	{
		if (userId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			(long Count, bool Won)? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				(long Count, bool Won)? tuple;
				try
				{
					await ExecuteAsync(connection, transaction, "INSERT INTO nth_purchase(cycle,count) VALUES(@c,1) ON DUPLICATE KEY UPDATE count=count+1", ("@c", config.Cycle));
					MySqlCommand command = new MySqlCommand("SELECT count FROM nth_purchase WHERE cycle=@c", connection, transaction);
					long count;
					try
					{
						command.Parameters.AddWithValue("@c", config.Cycle);
						count = Convert.ToInt64((await command.ExecuteScalarAsync()) ?? ((object)0L));
					}
					finally
					{
						if (command != null)
						{
							await command.DisposeAsync();
						}
					}
					bool won = EventBlock3Rules.NthWins(config, count);
					if (won)
					{
						await InsertPackagePresentAsync(connection, transaction, userId, config.Gift);
					}
					await transaction.CommitAsync();
					tuple = (count, won);
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = tuple;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "CountNthPurchaseAsync(user={0}): {1}", userId, ex.Message);
			return null;
		}
	}

	private static async Task InsertPremiumGiftAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, PremiumGift gift, long nowMarker)
	{
		MySqlCommand insert = new MySqlCommand("INSERT INTO pendingpresents(present_id,user_id,added_time,level,limittime,periodstart,exp,sender_char,note,posted) VALUES(@item,@u,NOW(),@level,@limit,0,0,'','PremiumPack Item',1)", connection, transaction);
		try
		{
			insert.Parameters.AddWithValue("@item", gift.ItemId);
			insert.Parameters.AddWithValue("@u", userId);
			insert.Parameters.AddWithValue("@level", RecordLevel925.InitialLevel(gift.ItemId));
			insert.Parameters.AddWithValue("@limit", TemporaryGiftRules.LimitTime(gift.ItemId, EventBlock3Rules.GiftLimit(gift, nowMarker), nowMarker));
			await insert.ExecuteNonQueryAsync();
			await ExecuteCountAsync(connection, transaction, "INSERT INTO logpresent(pending_id,present_id,sender_id,user_id,present_time) VALUES(@pending,@item,@u,@u,NOW())", ("@pending", insert.LastInsertedId), ("@item", gift.ItemId), ("@u", userId));
		}
		finally
		{
			if (insert != null)
			{
				await insert.DisposeAsync();
			}
		}
	}

	public async Task<IReadOnlyList<(int PackId, DateTime Ends, int LastDay)>?> PremiumPacksAsync(int userId)
	{
		if (userId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			IReadOnlyList<(int PackId, DateTime Ends, int LastDay)> result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT pack_id,ends,last_day FROM premium_pack WHERE userid=@u AND ends>NOW() ORDER BY pack_id", connection);
				IReadOnlyList<(int PackId, DateTime Ends, int LastDay)> readOnlyList2;
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					IReadOnlyList<(int PackId, DateTime Ends, int LastDay)> readOnlyList;
					try
					{
						List<(int, DateTime, int)> packs = new List<(int, DateTime, int)>();
						while (await reader.ReadAsync())
						{
							packs.Add((reader.GetInt32(0), reader.GetDateTime(1), reader.GetInt32(2)));
						}
						readOnlyList = packs;
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
					readOnlyList2 = readOnlyList;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = readOnlyList2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "PremiumPacksAsync(user={0}): {1}", userId, ex.Message);
			return null;
		}
	}

	public async Task<(byte Result, DateTime Ends)> BuyPremiumPackAsync(int userId, string account, PremiumPackDefinition pack, int price, int today)
	{
		if (userId <= 0 || string.IsNullOrEmpty(account) || price < 0)
		{
			return (Result: 5, Ends: default(DateTime));
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			(byte AlreadyApplied, DateTime) result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				(byte AlreadyApplied, DateTime) tuple2;
				try
				{
					MySqlCommand owned = new MySqlCommand("SELECT COUNT(*) FROM premium_pack WHERE userid=@u AND pack_id=@p AND ends>NOW() FOR UPDATE", connection, transaction);
					(byte AlreadyApplied, DateTime) tuple;
					try
					{
						owned.Parameters.AddWithValue("@u", userId);
						owned.Parameters.AddWithValue("@p", pack.Id);
						if (Convert.ToInt64((await owned.ExecuteScalarAsync()) ?? ((object)0L)) > 0)
						{
							await transaction.RollbackAsync();
							tuple = (AlreadyApplied: 4, default(DateTime));
							goto IL_0405;
						}
					}
					finally
					{
						if (owned != null)
						{
							await owned.DisposeAsync();
						}
					}
					owned = new MySqlCommand("SELECT cash+rcash FROM cash WHERE id=@account FOR UPDATE", connection, transaction);
					long balance;
					try
					{
						owned.Parameters.AddWithValue("@account", account);
						balance = Convert.ToInt64((await owned.ExecuteScalarAsync()) ?? ((object)0L));
					}
					finally
					{
						if (owned != null)
						{
							await owned.DisposeAsync();
						}
					}
					if (balance < price)
					{
						await transaction.RollbackAsync();
						tuple2 = (AlreadyApplied: 3, default(DateTime));
					}
					else
					{
						bool flag = price > 0;
						if (flag)
						{
							flag = await ExecuteCountAsync(connection, transaction, SpendableCashUpdateSql("@cash"), ("@cash", balance - price), ("@account", account)) != 1;
						}
						if (flag)
						{
							throw new InvalidOperationException("Cuenta de cash no encontrada.");
						}
						DateTime now = DateTime.Now;
						DateTime ends = new DateTime(now.Year, now.Month, now.Day, now.Hour, now.Minute, 0).AddDays(pack.Days);
						await ExecuteAsync(connection, transaction, "INSERT INTO premium_pack(userid,pack_id,ends,last_day) VALUES(@u,@p,@e,@d) ON DUPLICATE KEY UPDATE ends=VALUES(ends),last_day=VALUES(last_day)", ("@u", userId), ("@p", pack.Id), ("@e", ends), ("@d", today));
						long marker = StageLevelFreePolicy.CurrentMinuteMarker(now);
						foreach (PremiumGift gift in pack.Gifts)
						{
							await InsertPremiumGiftAsync(connection, transaction, userId, gift, marker);
						}
						await transaction.CommitAsync();
						tuple2 = (AlreadyApplied: 0, ends);
					}
					goto end_IL_01d1;
					IL_0405:
					tuple2 = tuple;
					end_IL_01d1:;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = tuple2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "BuyPremiumPackAsync(user={0}, pack={1}): {2}", userId, pack.Id, ex.Message);
			return (Result: 1, Ends: default(DateTime));
		}
	}

	public async Task<bool?> DeliverPremiumPackDailyAsync(int userId, PremiumPackDefinition pack, int today)
	{
		if (userId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool? flag3;
				try
				{
					MySqlCommand command = new MySqlCommand("SELECT ends,last_day FROM premium_pack WHERE userid=@u AND pack_id=@p FOR UPDATE", connection, transaction);
					DateTime ends;
					int lastDay;
					bool? flag2;
					try
					{
						command.Parameters.AddWithValue("@u", userId);
						command.Parameters.AddWithValue("@p", pack.Id);
						MySqlDataReader reader = await command.ExecuteReaderAsync();
						bool? flag;
						try
						{
							if (!(await reader.ReadAsync()))
							{
								await reader.DisposeAsync();
								await transaction.RollbackAsync();
								flag = false;
								goto IL_04ff;
							}
							ends = reader.GetDateTime(0);
							lastDay = reader.GetInt32(1);
						}
						finally
						{
							if (reader != null)
							{
								await reader.DisposeAsync();
							}
						}
						goto end_IL_01fa;
						IL_04ff:
						flag2 = flag;
						goto IL_05d1;
						end_IL_01fa:;
					}
					finally
					{
						if (command != null)
						{
							await command.DisposeAsync();
						}
					}
					DateTime now = DateTime.Now;
					if (!EventBlock3Rules.PremiumDeliveryDue(pack, ends, lastDay, today, now))
					{
						await transaction.RollbackAsync();
						flag3 = false;
					}
					else
					{
						long marker = StageLevelFreePolicy.CurrentMinuteMarker(now);
						foreach (PremiumGift gift in pack.Gifts)
						{
							await InsertPremiumGiftAsync(connection, transaction, userId, gift, marker);
						}
						await ExecuteAsync(connection, transaction, "UPDATE premium_pack SET last_day=@d WHERE userid=@u AND pack_id=@p", ("@d", today), ("@u", userId), ("@p", pack.Id));
						await transaction.CommitAsync();
						flag3 = true;
					}
					goto end_IL_01b3;
					IL_05d1:
					flag3 = flag2;
					end_IL_01b3:;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag3;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "DeliverPremiumPackDailyAsync(user={0}, pack={1}): {2}", userId, pack.Id, ex.Message);
			return null;
		}
	}

	public async Task<uint> LoadEventPointsAsync(int userId)
	{
		_ = 2;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			uint result;
			try
			{
				await connection.OpenAsync();
				result = await EventPointsInAsync(connection, null, userId);
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "LoadEventPointsAsync({0}): {1}", userId, ex.Message);
			return 0u;
		}
	}

	public async Task<uint?> AddEventPointsAsync(int userId, uint points)
	{
		if (userId <= 0 || points == 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			uint? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync();
				uint? num;
				try
				{
					if (await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET eventpoint=eventpoint+@n WHERE id=@u", ("@n", points), ("@u", userId)) != 1)
					{
						await transaction.RollbackAsync();
						num = null;
					}
					else
					{
						uint total = await EventPointsInAsync(connection, transaction, userId);
						await transaction.CommitAsync();
						num = total;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "AddEventPointsAsync(user={0}, +{1}): {2}", userId, points, ex.Message);
			return null;
		}
	}

	public async Task<ConsumeResult> RedeemEventPointBagAsync(int userId, StorageItem bag, int points)
	{
		if (userId <= 0 || bag.Id <= 0 || points <= 0)
		{
			return default(ConsumeResult);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ConsumeResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				ConsumeResult consumeResult;
				try
				{
					if (!(await AllLiveAsync(connection, transaction, userId, bag)))
					{
						await transaction.RollbackAsync();
						consumeResult = default(ConsumeResult);
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, bag.Id, userId);
						await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET eventpoint=eventpoint+@n WHERE id=@u", ("@n", points), ("@u", userId));
						uint total = await EventPointsInAsync(connection, transaction, userId);
						await transaction.CommitAsync();
						Log.Ok("shop", "bolsa de puntos de evento: user={0} fila={1} +{2} -> {3}", userId, bag.Id, points, total);
						consumeResult = new ConsumeResult(Success: true, total);
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = consumeResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "RedeemEventPointBagAsync(user={0}, fila={1}): {2}", userId, bag.Id, ex.Message);
			return default(ConsumeResult);
		}
	}

	public Task<EventShopResult> BuyEventShopItemAsync(EventShopCommand request)
	{
		return BuyPointShopItemAsync(request, "eventpoint", "tienda de evento");
	}

	public Task<EventShopResult> BuyClanShopItemAsync(EventShopCommand request)
	{
		return BuyPointShopItemAsync(request, "clanpoint", "tienda de clan");
	}

	private async Task<EventShopResult> BuyPointShopItemAsync(EventShopCommand request, string column, string shop)
	{
		if (request.UserId <= 0 || request.Price <= 0 || request.Cell < 0)
		{
			return new EventShopResult(StorageMutationStatus.Failed);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			EventShopResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				EventShopResult eventShopResult;
				try
				{
					StorageMutationStatus charged = await ChargePointsAsync(connection, transaction, column, request.UserId, request.Price);
					bool flag = charged == StorageMutationStatus.Success;
					if (flag)
					{
						flag = await StorageCellTakenAsync(connection, transaction, request);
					}
					if (flag)
					{
						charged = StorageMutationStatus.NoSpace;
					}
					if (charged != 0)
					{
						await transaction.RollbackAsync();
						StorageMutationStatus status = charged;
						eventShopResult = new EventShopResult(status, await PointsInAsync(connection, null, column, request.UserId));
					}
					else
					{
						int row = await InsertInventoryItemAsync(connection, transaction, request.UserId, request.ItemId, request.Cell, 0, request.LimitTime, 0L, request.PeriodStart);
						uint total = await PointsInAsync(connection, transaction, column, request.UserId);
						await transaction.CommitAsync();
						Log.Ok("shop", "{0}: user={1} objeto={2} -{3} -> {4}", shop, request.UserId, request.ItemId, request.Price, total);
						eventShopResult = new EventShopResult(StorageMutationStatus.Success, total, row);
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = eventShopResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "{0} (user={1}, objeto={2}): {3}", shop, request.UserId, request.ItemId, ex.Message);
			return new EventShopResult(StorageMutationStatus.Failed);
		}
	}

	public async Task<EventShopResult> BuyEventLuckyKeyAsync(int userId, int price)
	{
		if (userId <= 0 || price <= 0)
		{
			return new EventShopResult(StorageMutationStatus.Failed);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			EventShopResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				EventShopResult eventShopResult;
				try
				{
					StorageMutationStatus charged = await ChargeEventPointsAsync(connection, transaction, userId, price);
					if (charged != 0)
					{
						await transaction.RollbackAsync();
						StorageMutationStatus status = charged;
						eventShopResult = new EventShopResult(status, await EventPointsInAsync(connection, null, userId));
					}
					else
					{
						await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET luckykey=luckykey+1 WHERE id=@u", ("@u", userId));
						MySqlCommand keys = new MySqlCommand("SELECT luckykey FROM usergameinfo WHERE id=@u", connection, transaction);
						EventShopResult eventShopResult2;
						try
						{
							keys.Parameters.AddWithValue("@u", userId);
							uint luckyKeys = checked((uint)Convert.ToInt64(await keys.ExecuteScalarAsync()));
							uint total = await EventPointsInAsync(connection, transaction, userId);
							await transaction.CommitAsync();
							Log.Ok("shop", "tienda de evento: user={0} Lucky Key -{1} -> {2}, llaves={3}", userId, price, total, luckyKeys);
							eventShopResult2 = new EventShopResult(StorageMutationStatus.Success, total, 0, luckyKeys);
						}
						finally
						{
							if (keys != null)
							{
								await keys.DisposeAsync();
							}
						}
						eventShopResult = eventShopResult2;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = eventShopResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "BuyEventLuckyKeyAsync(user={0}): {1}", userId, ex.Message);
			return new EventShopResult(StorageMutationStatus.Failed);
		}
	}

	private static Task<StorageMutationStatus> ChargeEventPointsAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int price)
	{
		return ChargePointsAsync(connection, transaction, "eventpoint", userId, price);
	}

	private static async Task<StorageMutationStatus> ChargePointsAsync(MySqlConnection connection, MySqlTransaction transaction, string column, int userId, int price)
	{
		return (await ExecuteCountAsync(connection, transaction, $"UPDATE usergameinfo SET {column}=COALESCE({column},0)-@p WHERE id=@u AND COALESCE({column},0)>=@p", ("@p", price), ("@u", userId)) != 1) ? StorageMutationStatus.InsufficientFunds : StorageMutationStatus.Success;
	}

	private static async Task<bool> StorageCellTakenAsync(MySqlConnection connection, MySqlTransaction transaction, EventShopCommand request)
	{
		MySqlCommand command = new MySqlCommand("SELECT COUNT(*) FROM useriteminfo WHERE userid=@u AND characterid=0 AND slot=@cell FOR UPDATE", connection, transaction);
		bool result;
		try
		{
			command.Parameters.AddWithValue("@u", request.UserId);
			command.Parameters.AddWithValue("@cell", request.Cell);
			result = Convert.ToInt64(await command.ExecuteScalarAsync()) > 0;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static Task<uint> EventPointsInAsync(MySqlConnection connection, MySqlTransaction? transaction, int userId)
	{
		return PointsInAsync(connection, transaction, "eventpoint", userId);
	}

	private static async Task<uint> PointsInAsync(MySqlConnection connection, MySqlTransaction? transaction, string column, int userId)
	{
		MySqlCommand command = new MySqlCommand("SELECT COALESCE(" + column + ",0) FROM usergameinfo WHERE id=@u", connection, transaction);
		uint result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			result = checked((uint)Math.Max(0, Convert.ToInt32((await command.ExecuteScalarAsync()) ?? ((object)0))));
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	public async Task SynchronizeEventRulesCatalogAsync(EventRulesCatalog catalog)
	{
		MySqlConnection connection = new MySqlConnection(_conn);
		try
		{
			await connection.OpenAsync();
			await Exec(connection, "CREATE TABLE IF NOT EXISTS stage_reward_v925 (map_id INT NOT NULL,item_id INT NOT NULL,PRIMARY KEY(map_id,item_id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
			await Exec(connection, "CREATE TABLE IF NOT EXISTS stage_equipment_effect_v925 (item_id INT NOT NULL,effect_index TINYINT UNSIGNED NOT NULL,effect_type INT NOT NULL,terms_value INT NOT NULL,target_value INT NOT NULL,time_ms INT NOT NULL,chance INT NOT NULL,effect_value INT NOT NULL,delay_time_ms INT NOT NULL,PRIMARY KEY(item_id,effect_index)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
			await Exec(connection, "CREATE TABLE IF NOT EXISTS special_discount_v925 (item_id INT NOT NULL PRIMARY KEY,buy_type INT NOT NULL,price INT NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
			await Exec(connection, "CREATE TABLE IF NOT EXISTS event_kill_count_v925 (grade INT NOT NULL PRIMARY KEY,color_red TINYINT UNSIGNED NOT NULL,color_green TINYINT UNSIGNED NOT NULL,color_blue TINYINT UNSIGNED NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
			await Exec(connection, "CREATE TABLE IF NOT EXISTS event_display_v925 (id TINYINT NOT NULL PRIMARY KEY,popup_percentage INT NOT NULL,notice_image_count INT NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
			MySqlCommand reward = new MySqlCommand("INSERT INTO stage_reward_v925(map_id,item_id) VALUES(@map,@item) ON DUPLICATE KEY UPDATE item_id=VALUES(item_id)", connection);
			try
			{
				foreach (StageRewardDefinition rule in catalog.StageRewards)
				{
					foreach (int itemId in rule.ItemIds)
					{
						reward.Parameters.Clear();
						reward.Parameters.AddWithValue("@map", rule.MapId);
						reward.Parameters.AddWithValue("@item", itemId);
						await reward.ExecuteNonQueryAsync();
					}
				}
				MySqlCommand effect = new MySqlCommand("INSERT INTO stage_equipment_effect_v925(item_id,effect_index,effect_type,terms_value,target_value,time_ms,chance,effect_value,delay_time_ms) VALUES(@item,@index,@type,@terms,@target,@time,@chance,@value,@delay) ON DUPLICATE KEY UPDATE effect_type=VALUES(effect_type),terms_value=VALUES(terms_value),target_value=VALUES(target_value),time_ms=VALUES(time_ms),chance=VALUES(chance),effect_value=VALUES(effect_value),delay_time_ms=VALUES(delay_time_ms)", connection);
				try
				{
					foreach (EquipmentEffectsDefinition rule2 in catalog.EquipmentEffects)
					{
						for (int index = 0; index < rule2.Effects.Count; index++)
						{
							EquipmentEffectDefinition equipmentEffectDefinition = rule2.Effects[index];
							effect.Parameters.Clear();
							effect.Parameters.AddWithValue("@item", rule2.ItemId);
							effect.Parameters.AddWithValue("@index", index + 1);
							effect.Parameters.AddWithValue("@type", equipmentEffectDefinition.EffectType);
							effect.Parameters.AddWithValue("@terms", equipmentEffectDefinition.Terms);
							effect.Parameters.AddWithValue("@target", equipmentEffectDefinition.Target);
							effect.Parameters.AddWithValue("@time", equipmentEffectDefinition.TimeMs);
							effect.Parameters.AddWithValue("@chance", equipmentEffectDefinition.Chance);
							effect.Parameters.AddWithValue("@value", equipmentEffectDefinition.Value);
							effect.Parameters.AddWithValue("@delay", equipmentEffectDefinition.DelayTimeMs);
							await effect.ExecuteNonQueryAsync();
						}
					}
					MySqlCommand discount = new MySqlCommand("INSERT INTO special_discount_v925(item_id,buy_type,price) VALUES(@item,@type,@price) ON DUPLICATE KEY UPDATE buy_type=VALUES(buy_type),price=VALUES(price)", connection);
					try
					{
						foreach (SpecialDiscountDefinition specialDiscount in catalog.SpecialDiscounts)
						{
							discount.Parameters.Clear();
							discount.Parameters.AddWithValue("@item", specialDiscount.ItemId);
							discount.Parameters.AddWithValue("@type", specialDiscount.BuyType);
							discount.Parameters.AddWithValue("@price", specialDiscount.Price);
							await discount.ExecuteNonQueryAsync();
						}
						MySqlCommand kill = new MySqlCommand("INSERT INTO event_kill_count_v925(grade,color_red,color_green,color_blue) VALUES(@grade,@red,@green,@blue) ON DUPLICATE KEY UPDATE color_red=VALUES(color_red),color_green=VALUES(color_green),color_blue=VALUES(color_blue)", connection);
						try
						{
							foreach (KillCountDefinition item in catalog.KillCount)
							{
								kill.Parameters.Clear();
								kill.Parameters.AddWithValue("@grade", item.Grade);
								kill.Parameters.AddWithValue("@red", item.Red);
								kill.Parameters.AddWithValue("@green", item.Green);
								kill.Parameters.AddWithValue("@blue", item.Blue);
								await kill.ExecuteNonQueryAsync();
							}
							MySqlCommand display = new MySqlCommand("INSERT INTO event_display_v925(id,popup_percentage,notice_image_count) VALUES(1,@popup,@notice) ON DUPLICATE KEY UPDATE popup_percentage=VALUES(popup_percentage),notice_image_count=VALUES(notice_image_count)", connection);
							try
							{
								display.Parameters.AddWithValue("@popup", catalog.PopupPercentage);
								display.Parameters.AddWithValue("@notice", catalog.NoticeImageCount);
								await display.ExecuteNonQueryAsync();
							}
							finally
							{
								if (display != null)
								{
									await display.DisposeAsync();
								}
							}
						}
						finally
						{
							if (kill != null)
							{
								await kill.DisposeAsync();
							}
						}
					}
					finally
					{
						if (discount != null)
						{
							await discount.DisposeAsync();
						}
					}
				}
				finally
				{
					if (effect != null)
					{
						await effect.DisposeAsync();
					}
				}
			}
			finally
			{
				if (reward != null)
				{
					await reward.DisposeAsync();
				}
			}
		}
		finally
		{
			if (connection != null)
			{
				await connection.DisposeAsync();
			}
		}
	}

	private static async Task EnsureGachaSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "ALTER TABLE usergameinfo ADD COLUMN IF NOT EXISTS gachaticket1 INT NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS gachaticket2 INT NOT NULL DEFAULT 0");
	}

	public async Task<GachaTickets> LoadGachaTicketsAsync(int userId)
	{
		_ = 5;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			GachaTickets result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT gachaticket1,gachaticket2 FROM usergameinfo WHERE id=@u", connection);
				GachaTickets gachaTickets2;
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					GachaTickets gachaTickets;
					try
					{
						gachaTickets = ((await reader.ReadAsync()) ? new GachaTickets(reader.GetInt32(0), reader.GetInt32(1)) : default(GachaTickets));
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
					gachaTickets2 = gachaTickets;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = gachaTickets2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("gacha", "LoadGachaTicketsAsync({0}): {1}", userId, ex.Message);
			return default(GachaTickets);
		}
	}

	public async Task<GachaTickets?> RedeemGachaTicketAsync(int userId, StorageItem ticket, bool second, int amount)
	{
		if (userId <= 0 || ticket.Id <= 0 || amount <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			GachaTickets? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				GachaTickets? gachaTickets;
				try
				{
					if (!(await AllLiveAsync(connection, transaction, userId, ticket)))
					{
						await transaction.RollbackAsync();
						gachaTickets = null;
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, ticket.Id, userId);
						string value = (second ? "gachaticket2" : "gachaticket1");
						await ExecuteCountAsync(connection, transaction, $"UPDATE usergameinfo SET {value}={value}+@n WHERE id=@u", ("@n", amount), ("@u", userId));
						GachaTickets totals = await LoadTicketsAsync(connection, transaction, userId);
						await transaction.CommitAsync();
						Log.Ok("gacha", "ticket: user={0} fila={1} ({2}) +{3} {4} -> 1st={5} 2nd={6}", userId, ticket.Id, ticket.ItemId, amount, second ? "2nd" : "1st", totals.First, totals.Second);
						gachaTickets = totals;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = gachaTickets;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("gacha", "RedeemGachaTicketAsync(user={0}, fila={1}): {2}", userId, ticket.Id, ex.Message);
			return null;
		}
	}

	public async Task<GachaChargeStatus> SpinGachaAsync(GachaSpin spin)
	{
		if (spin.UserId <= 0 || spin.Price < 0)
		{
			return GachaChargeStatus.Failed;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			GachaChargeStatus result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				GachaChargeStatus gachaChargeStatus;
				try
				{
					if (!(await ChargeGachaAsync(connection, transaction, spin)))
					{
						await transaction.RollbackAsync();
						gachaChargeStatus = GachaChargeStatus.NoMoney;
					}
					else
					{
						if (spin.PrizeItemId > 0)
						{
							long num = await InsertGachaPresentAsync(connection, transaction, spin);
							Log.Ok("gacha", "premio: user={0} objeto {1} ({2} días) pending={3} pago={4}", spin.UserId, spin.PrizeItemId, spin.PrizeLimitDays, num, spin.Payment);
						}
						await transaction.CommitAsync();
						gachaChargeStatus = GachaChargeStatus.Success;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = gachaChargeStatus;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("gacha", "SpinGachaAsync(user={0}, premio={1}): {2}", spin.UserId, spin.PrizeItemId, ex.Message);
			return GachaChargeStatus.Failed;
		}
	}

	private static async Task<bool> ChargeGachaAsync(MySqlConnection connection, MySqlTransaction transaction, GachaSpin spin)
	{
		switch (spin.Payment)
		{
		case GachaPayment.Ticket1st:
		case GachaPayment.Ticket2nd:
		{
			string value = ((spin.Payment == GachaPayment.Ticket2nd) ? "gachaticket2" : "gachaticket1");
			return await ExecuteCountAsync(connection, transaction, $"UPDATE usergameinfo SET {value}={value}-1 WHERE id=@u AND {value}>0", ("@u", spin.UserId)) == 1;
		}
		case GachaPayment.Gold:
			return await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET gold=gold-@p WHERE id=@u AND gold>=@p", ("@p", spin.Price), ("@u", spin.UserId)) == 1;
		default:
		{
			MySqlCommand read = new MySqlCommand("SELECT cash+rcash FROM cash WHERE id=@account FOR UPDATE", connection, transaction);
			long balance;
			try
			{
				read.Parameters.AddWithValue("@account", spin.AccountId);
				balance = Convert.ToInt64((await read.ExecuteScalarAsync()) ?? ((object)0L));
			}
			finally
			{
				if (read != null)
				{
					await read.DisposeAsync();
				}
			}
			if (balance < spin.Price)
			{
				return false;
			}
			return await ExecuteCountAsync(connection, transaction, SpendableCashUpdateSql("@cash"), ("@cash", balance - spin.Price), ("@account", spin.AccountId)) == 1;
		}
		}
	}

	private static async Task<long> InsertGachaPresentAsync(MySqlConnection connection, MySqlTransaction transaction, GachaSpin spin)
	{
		MySqlCommand insert = new MySqlCommand("INSERT INTO pendingpresents(present_id,user_id,added_time,level,limittime,periodstart,exp,sender_char,note,posted) VALUES(@item,@u,NOW(),@level,IF(@days>0,((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))+@days*1440,0),IF(@days>0,((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())),0),0,'Gachapon','Gachapon Item',1)", connection, transaction);
		long result;
		try
		{
			insert.Parameters.AddWithValue("@item", spin.PrizeItemId);
			insert.Parameters.AddWithValue("@u", spin.UserId);
			insert.Parameters.AddWithValue("@level", RecordLevel925.InitialLevel(spin.PrizeItemId));
			insert.Parameters.AddWithValue("@days", TemporaryGiftRules.IsAlwaysTemporary(spin.PrizeItemId) ? 7 : spin.PrizeLimitDays);
			await insert.ExecuteNonQueryAsync();
			long pending = insert.LastInsertedId;
			await ExecuteCountAsync(connection, transaction, "INSERT INTO logpresent(pending_id,present_id,sender_id,user_id,present_time) VALUES(@pending,@item,@u,@u,NOW())", ("@pending", pending), ("@item", spin.PrizeItemId), ("@u", spin.UserId));
			result = pending;
		}
		finally
		{
			if (insert != null)
			{
				await insert.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<GachaTickets> LoadTicketsAsync(MySqlConnection connection, MySqlTransaction transaction, int userId)
	{
		MySqlCommand command = new MySqlCommand("SELECT gachaticket1,gachaticket2 FROM usergameinfo WHERE id=@u", connection, transaction);
		GachaTickets result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			GachaTickets gachaTickets;
			try
			{
				gachaTickets = ((await reader.ReadAsync()) ? new GachaTickets(reader.GetInt32(0), reader.GetInt32(1)) : default(GachaTickets));
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = gachaTickets;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task EnsureGamePointSettlementSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "CREATE TABLE IF NOT EXISTS game_point_settlement_ledger (match_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,round_no TINYINT UNSIGNED NOT NULL,character_id INT NOT NULL,usergameinfo_id INT NOT NULL,exp INT UNSIGNED NOT NULL,gold INT UNSIGNED NOT NULL,exp_before BIGINT NOT NULL,exp_after BIGINT NOT NULL,level_before TINYINT UNSIGNED NOT NULL,level_after TINYINT UNSIGNED NOT NULL,level_point_before TINYINT UNSIGNED NOT NULL,level_point_after TINYINT UNSIGNED NOT NULL,created_at DATETIME(6) NOT NULL,PRIMARY KEY(match_id,round_no,character_id)) ENGINE=InnoDB");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS game_point_cell_settlement_ledger (match_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,round_no TINYINT UNSIGNED NOT NULL,character_id INT NOT NULL,cell_index TINYINT UNSIGNED NOT NULL,slot_no TINYINT UNSIGNED NOT NULL,row_id INT NOT NULL,item_id INT NOT NULL,reported_exp INT UNSIGNED NOT NULL,applied_exp INT UNSIGNED NOT NULL,level_before TINYINT UNSIGNED NOT NULL,level_after TINYINT UNSIGNED NOT NULL,exp_before BIGINT NOT NULL,exp_after BIGINT NOT NULL,PRIMARY KEY(match_id,round_no,character_id,cell_index)) ENGINE=InnoDB");
	}

	public async Task EnsureGamePointSettlementSchemaAsync()
	{
		MySqlConnection connection = new MySqlConnection(_conn);
		try
		{
			await connection.OpenAsync();
			await EnsureGamePointSettlementSchemaAsync(connection);
		}
		finally
		{
			if (connection != null)
			{
				await connection.DisposeAsync();
			}
		}
	}

	public async Task<GamePointSettlementResult> SettleGamePointAsync(GamePointSettlementRequest request)
	{
		if (!IsValid(request))
		{
			return Failed(request.Before);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			GamePointSettlementResult result2;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync();
				GamePointSettlementResult gamePointSettlementResult;
				try
				{
					GamePointSettlementResult result = await ApplyGamePointAsync(connection, transaction, request);
					await transaction.CommitAsync();
					gamePointSettlementResult = result;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result2 = gamePointSettlementResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result2;
		}
		catch (Exception ex)
		{
			Log.Error("db", "SettleGamePointAsync({0}/{1}/{2}): {3}", request.Identity.MatchId, request.Identity.Round, request.Identity.CharacterId, ex.Message);
			return Failed(request.Before);
		}
	}

	private static async Task<GamePointSettlementResult> ApplyGamePointAsync(MySqlConnection connection, MySqlTransaction transaction, GamePointSettlementRequest request)
	{
		MySqlCommand insert = BuildGamePointInsert(connection, transaction, request);
		GamePointSettlementResult result;
		try
		{
			if (await insert.ExecuteNonQueryAsync() == 0)
			{
				GamePointSettlementResult replay = await ReadReplayAsync(connection, transaction, request);
				await VerifyCellReplayAsync(connection, transaction, request);
				result = replay;
			}
			else
			{
				await VerifyProgressionRowsAsync(connection, transaction, request);
				await VerifyCellProgressionRowsAsync(connection, transaction, request.Identity.GameInfoId, request.Cells);
				await UpdateProgressionAsync(connection, transaction, request);
				await UpdateCellProgressionRowsAsync(connection, transaction, request.Cells);
				await InsertCellLedgerAsync(connection, transaction, request);
				result = new GamePointSettlementResult(GamePointSettlementStatus.Applied, request.Before.Level, request.After);
			}
		}
		finally
		{
			if (insert != null)
			{
				await insert.DisposeAsync();
			}
		}
		return result;
	}

	private static MySqlCommand BuildGamePointInsert(MySqlConnection connection, MySqlTransaction transaction, GamePointSettlementRequest request)
	{
		MySqlCommand mySqlCommand = new MySqlCommand("INSERT IGNORE INTO game_point_settlement_ledger (match_id,round_no,character_id,usergameinfo_id,exp,gold,exp_before,exp_after,level_before,level_after,level_point_before,level_point_after,created_at) VALUES(@match,@round,@char,@game,@exp,@gold,@exp0,@exp1,@level0,@level1,@point0,@point1,UTC_TIMESTAMP(6))", connection, transaction);
		AddGamePointParameters(mySqlCommand, request);
		return mySqlCommand;
	}

	private static async Task<GamePointSettlementResult> ReadReplayAsync(MySqlConnection connection, MySqlTransaction transaction, GamePointSettlementRequest request)
	{
		MySqlCommand command = new MySqlCommand("SELECT usergameinfo_id,exp,gold,exp_after,level_before,level_after,level_point_after FROM game_point_settlement_ledger WHERE match_id=@match AND round_no=@round AND character_id=@char FOR UPDATE", connection, transaction);
		GamePointSettlementResult result;
		try
		{
			AddGamePointKey(command, request.Identity);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			GamePointSettlementResult gamePointSettlementResult;
			try
			{
				if (!(await reader.ReadAsync()) || reader.GetInt32(0) != request.Identity.GameInfoId || reader.GetUInt32(1) != request.Award.Exp || reader.GetUInt32(2) != request.Award.Gold)
				{
					throw new InvalidOperationException("Replay de game point con contenido diferente.");
				}
				CharacterProgressionState progression = new CharacterProgressionState(reader.GetInt64(3), reader.GetByte(5), reader.GetByte(6));
				gamePointSettlementResult = new GamePointSettlementResult(GamePointSettlementStatus.Replay, reader.GetByte(4), progression);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = gamePointSettlementResult;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task VerifyProgressionRowsAsync(MySqlConnection connection, MySqlTransaction transaction, GamePointSettlementRequest request)
	{
		MySqlCommand character = new MySqlCommand("SELECT exp,level,levelpoint FROM characterinfo WHERE id=@char FOR UPDATE", connection, transaction);
		try
		{
			character.Parameters.AddWithValue("@char", request.Identity.CharacterId);
			MySqlDataReader reader = await character.ExecuteReaderAsync();
			try
			{
				if (!(await reader.ReadAsync()))
				{
					throw new InvalidOperationException("Personaje del game point no encontrado.");
				}
				if (reader.GetInt64(0) != request.Before.Exp || reader.GetByte(1) != request.Before.Level || reader.GetInt32(2) != request.Before.LevelPoint)
				{
					throw new InvalidOperationException("Progresión en memoria difiere del banco.");
				}
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			MySqlCommand wallet = new MySqlCommand("SELECT id FROM usergameinfo WHERE id=@game FOR UPDATE", connection, transaction);
			try
			{
				wallet.Parameters.AddWithValue("@game", request.Identity.GameInfoId);
				if (await wallet.ExecuteScalarAsync() == null)
				{
					throw new InvalidOperationException("Saldo del game point no encontrada.");
				}
			}
			finally
			{
				if (wallet != null)
				{
					await wallet.DisposeAsync();
				}
			}
		}
		finally
		{
			if (character != null)
			{
				await character.DisposeAsync();
			}
		}
	}

	private static async Task UpdateProgressionAsync(MySqlConnection connection, MySqlTransaction transaction, GamePointSettlementRequest request)
	{
		MySqlCommand character = new MySqlCommand("UPDATE characterinfo SET exp=@exp,level=@level,levelpoint=@point WHERE id=@char", connection, transaction);
		try
		{
			character.Parameters.AddWithValue("@exp", request.After.Exp);
			character.Parameters.AddWithValue("@level", request.After.Level);
			character.Parameters.AddWithValue("@point", request.After.LevelPoint);
			character.Parameters.AddWithValue("@char", request.Identity.CharacterId);
			await character.ExecuteNonQueryAsync();
			MySqlCommand wallet = new MySqlCommand("UPDATE usergameinfo SET gold=gold+@gold WHERE id=@game", connection, transaction);
			try
			{
				wallet.Parameters.AddWithValue("@gold", request.Award.Gold);
				wallet.Parameters.AddWithValue("@game", request.Identity.GameInfoId);
				await wallet.ExecuteNonQueryAsync();
			}
			finally
			{
				if (wallet != null)
				{
					await wallet.DisposeAsync();
				}
			}
		}
		finally
		{
			if (character != null)
			{
				await character.DisposeAsync();
			}
		}
	}

	private static async Task InsertCellLedgerAsync(MySqlConnection connection, MySqlTransaction transaction, GamePointSettlementRequest request)
	{
		for (int index = 0; index < request.Cells.Count; index++)
		{
			CellProgressionChange cell = request.Cells[index];
			MySqlCommand command = new MySqlCommand("INSERT INTO game_point_cell_settlement_ledger (match_id,round_no,character_id,cell_index,slot_no,row_id,item_id,reported_exp,applied_exp,level_before,level_after,exp_before,exp_after) VALUES(@match,@round,@char,@index,@slot,@row,@item,@reported,@applied,@level0,@level1,@exp0,@exp1)", connection, transaction);
			try
			{
				AddGamePointKey(command, request.Identity);
				AddCellParameters(command, index, cell);
				await command.ExecuteNonQueryAsync();
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
		}
	}

	private static async Task VerifyCellReplayAsync(MySqlConnection connection, MySqlTransaction transaction, GamePointSettlementRequest request)
	{
		MySqlCommand command = new MySqlCommand("SELECT cell_index,slot_no,row_id,item_id,reported_exp,applied_exp,level_before,level_after,exp_before,exp_after FROM game_point_cell_settlement_ledger WHERE match_id=@match AND round_no=@round AND character_id=@char ORDER BY cell_index FOR UPDATE", connection, transaction);
		try
		{
			AddGamePointKey(command, request.Identity);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			try
			{
				int index = 0;
				while (await reader.ReadAsync())
				{
					if (index >= request.Cells.Count || !CellMatches(reader, request.Cells[index], index))
					{
						throw new InvalidOperationException("Replay de cell EXP con contenido diferente.");
					}
					index++;
				}
				if (index != request.Cells.Count)
				{
					throw new InvalidOperationException("Replay de cell EXP incompleto.");
				}
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private static bool CellMatches(DbDataReader reader, CellProgressionChange cell, int index)
	{
		if (reader.GetInt32(0) == index && reader.GetByte(1) == cell.Before.Slot && reader.GetInt32(2) == cell.Before.RowId && reader.GetInt32(3) == cell.Before.ItemId && Convert.ToUInt32(reader.GetValue(4)) == cell.ReportedExp && Convert.ToUInt32(reader.GetValue(5)) == cell.AppliedExp && reader.GetByte(6) == cell.Before.Level && reader.GetByte(7) == cell.After.Level && reader.GetInt64(8) == cell.Before.Exp)
		{
			return reader.GetInt64(9) == cell.After.Exp;
		}
		return false;
	}

	private static void AddCellParameters(MySqlCommand command, int index, CellProgressionChange cell)
	{
		command.Parameters.AddWithValue("@index", index);
		command.Parameters.AddWithValue("@slot", cell.Before.Slot);
		command.Parameters.AddWithValue("@row", cell.Before.RowId);
		command.Parameters.AddWithValue("@item", cell.Before.ItemId);
		command.Parameters.AddWithValue("@reported", cell.ReportedExp);
		command.Parameters.AddWithValue("@applied", cell.AppliedExp);
		command.Parameters.AddWithValue("@level0", cell.Before.Level);
		command.Parameters.AddWithValue("@level1", cell.After.Level);
		command.Parameters.AddWithValue("@exp0", cell.Before.Exp);
		command.Parameters.AddWithValue("@exp1", cell.After.Exp);
	}

	private static void AddGamePointParameters(MySqlCommand command, GamePointSettlementRequest request)
	{
		AddGamePointKey(command, request.Identity);
		command.Parameters.AddWithValue("@game", request.Identity.GameInfoId);
		command.Parameters.AddWithValue("@exp", request.Award.Exp);
		command.Parameters.AddWithValue("@gold", request.Award.Gold);
		command.Parameters.AddWithValue("@exp0", request.Before.Exp);
		command.Parameters.AddWithValue("@exp1", request.After.Exp);
		command.Parameters.AddWithValue("@level0", request.Before.Level);
		command.Parameters.AddWithValue("@level1", request.After.Level);
		command.Parameters.AddWithValue("@point0", request.Before.LevelPoint);
		command.Parameters.AddWithValue("@point1", request.After.LevelPoint);
	}

	private static void AddGamePointKey(MySqlCommand command, GamePointIdentity identity)
	{
		command.Parameters.AddWithValue("@match", identity.MatchId.ToString("N"));
		command.Parameters.AddWithValue("@round", identity.Round);
		command.Parameters.AddWithValue("@char", identity.CharacterId);
	}

	private static bool IsValid(GamePointSettlementRequest request)
	{
		if (request.Identity.MatchId == Guid.Empty || request.Identity.Round == 0 || request.Identity.CharacterId <= 0 || request.Identity.GameInfoId <= 0 || request.Before.Exp < 0 || request.After.Level < request.Before.Level)
		{
			return false;
		}
		if (request.Cells.Count != 0 && (request.Cells.Count != 3 || request.Cells.Select((CellProgressionChange cell) => cell.Before.Slot).Distinct().Count() != 3 || request.Cells.Any((CellProgressionChange cell) => !IsValidCell(cell))))
		{
			return false;
		}
		try
		{
			return request.After.Exp == checked(request.Before.Exp + request.Award.Exp);
		}
		catch (OverflowException)
		{
			return false;
		}
	}

	private static bool IsValidCell(CellProgressionChange cell)
	{
		if (cell.After.Slot != cell.Before.Slot || cell.After.RowId != cell.Before.RowId || cell.After.ItemId != cell.Before.ItemId || cell.After.ItemHandle != cell.Before.ItemHandle || cell.Before.Exp < 0 || cell.After.Exp < 0 || cell.After.Level < cell.Before.Level || cell.AppliedExp > 100 || cell.AppliedExp > cell.ReportedExp)
		{
			return false;
		}
		if (cell.Before.RowId > 0)
		{
			int itemId = cell.Before.ItemId;
			if (itemId >= 8000 && itemId < 9000 && cell.ReportedExp != 0)
			{
				try
				{
					long num = checked(cell.Before.Exp + cell.AppliedExp);
					return cell.AppliedExp == Math.Min(cell.ReportedExp, 100u) && ((cell.Before.Level < 99) ? (cell.After.Exp == num) : (cell.After.Exp <= num));
				}
				catch (OverflowException)
				{
					return false;
				}
			}
		}
		if (cell.AppliedExp == 0)
		{
			return cell.After == cell.Before;
		}
		return false;
	}

	private static GamePointSettlementResult Failed(CharacterProgressionState progression)
	{
		return new GamePointSettlementResult(GamePointSettlementStatus.Failed, progression.Level, progression);
	}

	private static async Task EnsureGradeSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "CREATE TABLE IF NOT EXISTS useritemgrade (row_id INT NOT NULL PRIMARY KEY,userid INT NOT NULL,grade TINYINT UNSIGNED NOT NULL DEFAULT 1,bless TINYINT UNSIGNED NOT NULL DEFAULT 0,options BINARY(12) NOT NULL,KEY ix_useritemgrade_user (userid)) ENGINE=InnoDB");
	}

	public async Task<Dictionary<int, ItemGrade>> LoadItemGradesAsync(int userId)
	{
		Dictionary<int, ItemGrade> grades = new Dictionary<int, ItemGrade>();
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT g.row_id,g.grade,g.bless,g.options FROM useritemgrade g JOIN useriteminfo i ON i.id=g.row_id AND i.userid=g.userid WHERE g.userid=@u", connection);
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					try
					{
						while (await reader.ReadAsync())
						{
							grades[reader.GetInt32(0)] = ReadGrade(reader, 1);
						}
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadItemGradesAsync({0}): {1}", userId, ex.Message);
		}
		return grades;
	}

	public async Task<bool> ApplyGradeUpAsync(GradeUpCommand request)
	{
		if (request.UserId <= 0 || !DistinctRows(request.Tool, request.Target))
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool flag2;
				try
				{
					StoredItem target = await LoadStoredItemAsync(connection, transaction, request.UserId, request.Target.Id, request.Target.ItemId);
					ItemGrade stored = await LoadGradeForUpdateAsync(connection, transaction, request.Target.Id);
					bool flag = target == null || target.Level != request.Target.Level || stored.Grade != request.Expected.Grade || stored.Bless != request.Expected.Bless;
					if (!flag)
					{
						flag = !(await AllLiveAsync(connection, transaction, request.UserId, request.Tool, request.Target));
					}
					if (flag)
					{
						await transaction.RollbackAsync();
						flag2 = false;
					}
					else
					{
						if (request.Decision.Upgraded)
						{
							await SaveGradeAsync(connection, transaction, request.UserId, request.Target.Id, request.Decision.Grade);
							await ExecuteCountAsync(connection, transaction, "UPDATE useriteminfo SET level=0 WHERE id=@id AND userid=@u", ("@id", request.Target.Id), ("@u", request.UserId));
						}
						await DeleteInventoryItemAsync(connection, transaction, request.Tool.Id, request.UserId);
						await transaction.CommitAsync();
						Log.Ok("shop", "Grade-up: user={0} fila={1} ({2}) grade {3}->{4} bless {5}->{6} (herramienta {7} fila {8})", request.UserId, request.Target.Id, request.Target.ItemId, stored.Grade, request.Decision.Grade.Grade, stored.Bless, request.Decision.Grade.Bless, request.Tool.ItemId, request.Tool.Id);
						flag2 = true;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "ApplyGradeUpAsync(user={0}, fila={1}): {2}", request.UserId, request.Target.Id, ex.Message);
			return false;
		}
	}

	private static async Task<ItemGrade> LoadGradeForUpdateAsync(MySqlConnection connection, MySqlTransaction transaction, int rowId)
	{
		MySqlCommand command = new MySqlCommand("SELECT grade,bless,options FROM useritemgrade WHERE row_id=@row FOR UPDATE", connection, transaction);
		ItemGrade result;
		try
		{
			command.Parameters.AddWithValue("@row", rowId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			ItemGrade itemGrade;
			try
			{
				itemGrade = ((await reader.ReadAsync()) ? ReadGrade(reader, 0) : ItemGrade.Default);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = itemGrade;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task SaveGradeAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int rowId, ItemGrade grade)
	{
		MySqlCommand command = new MySqlCommand("INSERT INTO useritemgrade (row_id,userid,grade,bless,options) VALUES (@row,@u,@g,@b,@o) ON DUPLICATE KEY UPDATE grade=@g,bless=@b,options=@o", connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@row", rowId);
			command.Parameters.AddWithValue("@u", userId);
			command.Parameters.AddWithValue("@g", grade.Grade);
			command.Parameters.AddWithValue("@b", grade.Bless);
			command.Parameters.AddWithValue("@o", grade.Options);
			await command.ExecuteNonQueryAsync();
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private static ItemGrade ReadGrade(MySqlDataReader reader, int first)
	{
		byte[] array = new byte[12];
		byte[] array2 = (byte[])reader.GetValue(first + 2);
		array2.AsSpan(0, Math.Min(array.Length, array2.Length)).CopyTo(array);
		return new ItemGrade(Convert.ToByte(reader.GetValue(first)), Convert.ToByte(reader.GetValue(first + 1)), array);
	}

	public async Task<int> PurgeExpiredInventoryAsync(int userId)
	{
		if (userId <= 0)
		{
			return -1;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			int result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("DELETE FROM useriteminfo WHERE userid=@u AND limittime>0 AND limittime<((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))", connection);
				int num2;
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					int num = await command.ExecuteNonQueryAsync();
					if (num > 0)
					{
						Log.Info("inventory", "vencimiento removeu {0} objeto(ns) del user {1}", num, userId);
					}
					num2 = num;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = num2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("inventory", "PurgeExpiredInventoryAsync({0}): {1}", userId, ex.Message);
			return -1;
		}
	}

	public async Task<int> UnpackSetInStorageAsync(int userId, StorageItem setItem, IReadOnlyList<int> members, int storageCapacity, bool inheritBoxState = true)
	{
		bool flag = members.Count == 0;
		if (!flag)
		{
			bool flag2 = ((storageCapacity < 1 || storageCapacity > 120) ? true : false);
			flag = flag2;
		}
		if (flag)
		{
			return 0;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			int result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync();
				int num;
				try
				{
					StoredItem set = await LoadStoredItemAsync(connection, transaction, userId, setItem.Id, setItem.ItemId);
					if (set == null)
					{
						num = 0;
					}
					else
					{
						if (set.Slot < 0 || set.Slot >= storageCapacity)
						{
							throw new InvalidOperationException("Set está fora de la capacidad del storage.");
						}
						HashSet<int> occupied = await LoadStorageSlotsAsync(connection, transaction, userId);
						occupied.Remove(set.Slot);
						await DeleteInventoryItemAsync(connection, transaction, set.Id, userId);
						int slot = set.Slot;
						long now = StageLevelFreePolicy.CurrentMinuteMarker(DateTime.Now);
						for (int index = 0; index < members.Count; index++)
						{
							await InsertInventoryItemAsync(connection, transaction, userId, members[index], slot, inheritBoxState ? set.Level : 0, TemporaryGiftRules.LimitTime(members[index], inheritBoxState ? set.LimitTime : 0, now), 0L);
							occupied.Add(slot);
							if (index + 1 < members.Count)
							{
								slot = FindNextStorageSlot(0, occupied);
								if (slot >= storageCapacity)
								{
									throw new InvalidOperationException("No hay espacio en el almacén para abrir el conjunto.");
								}
							}
						}
						await transaction.CommitAsync();
						Log.Ok("shop", "set {0} abierto en el useriteminfo (user {1}): {2} piezas", setItem.ItemId, userId, members.Count);
						num = members.Count;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "UnpackSetInStorageAsync({0},{1}): {2}", userId, setItem.Id, ex.Message);
			return 0;
		}
	}

	public async Task<List<StorageItem>> LoadStorageItemsAsync(int userId)
	{
		List<StorageItem> items = new List<StorageItem>();
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT id,itemid,level,slot,limittime,periodstart,postmark,appearance,exp,dyecolor FROM useriteminfo WHERE userid=@u AND characterid=0 AND (limittime=0 OR limittime>=((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))) ORDER BY id", connection);
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					try
					{
						while (await reader.ReadAsync())
						{
							items.Add(new StorageItem(reader.GetInt32(0), reader.GetInt32(1), reader.GetInt32(2), reader.GetInt32(3), reader.GetInt32(4), reader.GetInt32(5), reader.GetInt32(6) != 0, reader.GetInt32(7), reader.GetInt64(8), Convert.ToUInt32(reader.GetValue(9))));
						}
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadStorageItemsAsync({0}): {1}", userId, ex.Message);
		}
		return items;
	}

	public async Task<int> MoveInvalidItemsToStorageAsync(int userId, int characterId, IReadOnlyList<int> rowIds, int capacity)
	{
		if (rowIds.Count == 0)
		{
			return 0;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			int result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				int num;
				try
				{
					HashSet<int> occupied = await LoadStorageSlotsAsync(connection, transaction, userId);
					int moved = 0;
					foreach (int rowId in rowIds)
					{
						int slot = FindNextStorageSlot(0, occupied);
						if (slot >= capacity)
						{
							throw new InvalidOperationException("Storage sin espacio para equipamiento incompatible.");
						}
						MySqlCommand command = new MySqlCommand("UPDATE useriteminfo SET characterid=0,slot=@slot WHERE id=@id AND userid=@u AND characterid=@char", connection, transaction);
						try
						{
							command.Parameters.AddWithValue("@slot", slot);
							command.Parameters.AddWithValue("@id", rowId);
							command.Parameters.AddWithValue("@u", userId);
							command.Parameters.AddWithValue("@char", characterId);
							if (await command.ExecuteNonQueryAsync() != 1)
							{
								throw new InvalidOperationException($"Item no válido {rowId} cambió durante el ingreso.");
							}
							occupied.Add(slot);
							moved++;
						}
						finally
						{
							if (command != null)
							{
								await command.DisposeAsync();
							}
						}
					}
					await transaction.CommitAsync();
					num = moved;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "MoveInvalidItemsToStorageAsync({0},{1}): {2}", userId, characterId, ex.Message);
			return -1;
		}
	}

	public async Task<bool> RelocateActiveItemAsync(int userId, int characterId, int rowId, byte slot)
	{
		_ = 3;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("UPDATE useriteminfo SET slot=@slot WHERE id=@id AND userid=@u AND characterid=@char", connection);
				bool flag;
				try
				{
					command.Parameters.AddWithValue("@slot", slot);
					command.Parameters.AddWithValue("@id", rowId);
					command.Parameters.AddWithValue("@u", userId);
					command.Parameters.AddWithValue("@char", characterId);
					flag = await command.ExecuteNonQueryAsync() == 1;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "RelocateActiveItemAsync({0},{1},{2}): {3}", userId, characterId, rowId, ex.Message);
			return false;
		}
	}

	public async Task UpdateInventoryItemLevelAsync(int rowId, int level)
	{
		_ = 3;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("UPDATE useriteminfo SET level=@level WHERE id=@id", connection);
				try
				{
					command.Parameters.AddWithValue("@level", (byte)Math.Clamp(level, 0, 15));
					command.Parameters.AddWithValue("@id", rowId);
					await command.ExecuteNonQueryAsync();
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "UpdateInventoryItemLevelAsync({0},{1}): {2}", rowId, level, ex.Message);
		}
	}

	public async Task DeleteInventoryItemAsync(int rowId)
	{
		_ = 3;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("DELETE FROM useriteminfo WHERE id=@id", connection);
				try
				{
					command.Parameters.AddWithValue("@id", rowId);
					await command.ExecuteNonQueryAsync();
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "DeleteInventoryItemAsync({0}): {1}", rowId, ex.Message);
		}
	}

	public async Task<List<(int Cell, int ItemId, int Count)>> LoadQuickslotAsync(int userId, int characterId)
	{
		List<(int, int, int)> items = new List<(int, int, int)>();
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT ui.slot,ui.itemid,COUNT(*) FROM useriteminfo ui JOIN iteminfo def ON def.id=ui.itemid AND def.type=12 WHERE ui.userid=@u AND ui.characterid=@char AND ui.slot BETWEEN @first AND @last AND (ui.limittime=0 OR ui.limittime>=((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))) GROUP BY ui.slot,ui.itemid ORDER BY ui.slot", connection);
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					command.Parameters.AddWithValue("@char", characterId);
					command.Parameters.AddWithValue("@first", (byte)17);
					command.Parameters.AddWithValue("@last", (byte)22);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					try
					{
						while (await reader.ReadAsync())
						{
							items.Add((reader.GetInt32(0), reader.GetInt32(1), reader.GetInt32(2)));
						}
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadQuickslotAsync({0},{1}): {2}", userId, characterId, ex.Message);
		}
		return items;
	}

	public async Task<FieldPotionConsumeResult> ConsumeFieldPotionAsync(FieldPotionConsumeRequest request)
	{
		bool flag = request.UserId <= 0 || request.CharacterId <= 0 || !FieldPotionRules.IsPotionCell(request.Cell);
		if (!flag)
		{
			int itemId = request.ItemId;
			bool flag2 = ((itemId < 12000 || itemId > 12999) ? true : false);
			flag = flag2;
		}
		if (flag)
		{
			return new FieldPotionConsumeResult(Success: false);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			FieldPotionConsumeResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				FieldPotionConsumeResult fieldPotionConsumeResult;
				try
				{
					int? num = await LockFieldPotionRowAsync(connection, transaction, request);
					if (!num.HasValue)
					{
						fieldPotionConsumeResult = new FieldPotionConsumeResult(Success: false);
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, num.Value, request.UserId);
						int remaining = await CountFieldPotionAsync(connection, transaction, request);
						await transaction.CommitAsync();
						Log.Ok("potion", "poción consumida (uid={0}, char={1}, slot={2}, objeto={3}, restante={4})", request.UserId, request.CharacterId, request.Cell, request.ItemId, remaining);
						fieldPotionConsumeResult = new FieldPotionConsumeResult(Success: true, remaining);
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = fieldPotionConsumeResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "ConsumeFieldPotionAsync({0},{1},{2},{3}): {4}", request.UserId, request.CharacterId, request.Cell, request.ItemId, ex.Message);
			return new FieldPotionConsumeResult(Success: false);
		}
	}

	private static async Task<int?> LockFieldPotionRowAsync(MySqlConnection connection, MySqlTransaction transaction, FieldPotionConsumeRequest request)
	{
		MySqlCommand command = new MySqlCommand("SELECT id FROM useriteminfo WHERE userid=@u AND characterid=@char AND slot=@slot AND itemid=@item AND (limittime=0 OR limittime>=((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))) ORDER BY id LIMIT 1 FOR UPDATE", connection, transaction);
		int? result;
		try
		{
			command.Parameters.AddWithValue("@u", request.UserId);
			command.Parameters.AddWithValue("@char", request.CharacterId);
			command.Parameters.AddWithValue("@slot", request.Cell);
			command.Parameters.AddWithValue("@item", request.ItemId);
			object obj = await command.ExecuteScalarAsync();
			result = ((obj == null) ? null : new int?(Convert.ToInt32(obj)));
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<int> CountFieldPotionAsync(MySqlConnection connection, MySqlTransaction transaction, FieldPotionConsumeRequest request)
	{
		MySqlCommand command = new MySqlCommand("SELECT COUNT(*) FROM useriteminfo WHERE userid=@u AND characterid=@char AND slot=@slot AND itemid=@item AND (limittime=0 OR limittime>=((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())))", connection, transaction);
		int result;
		try
		{
			command.Parameters.AddWithValue("@u", request.UserId);
			command.Parameters.AddWithValue("@char", request.CharacterId);
			command.Parameters.AddWithValue("@slot", request.Cell);
			command.Parameters.AddWithValue("@item", request.ItemId);
			result = Convert.ToInt32(await command.ExecuteScalarAsync());
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	public async Task<bool> SaveInventoryLayoutAsync(int userId, int characterId, IReadOnlyList<int> activeItems, IReadOnlyList<int> activeRowIds, IReadOnlyList<int> boxItems, IReadOnlyList<int> boxRowIds, PotionRetag? retag = null, IReadOnlyList<int>? activeCounts = null, IReadOnlyList<int>? boxCounts = null)
	{
		if (userId <= 0 || characterId <= 0)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool flag;
				try
				{
					await LockInventoryAsync(connection, transaction, userId);
					if (retag.HasValue)
					{
						PotionRetag valueOrDefault = retag.GetValueOrDefault();
						await ExecuteCountAsync(connection, transaction, "UPDATE useriteminfo SET itemid=@to WHERE userid=@u AND characterid=0 AND slot=@slot AND itemid=@from", ("@to", valueOrDefault.To), ("@u", userId), ("@slot", valueOrDefault.Slot), ("@from", valueOrDefault.From));
					}
					await ResetPotionRowsAsync(connection, transaction, userId, characterId);
					PotionCells potions = new PotionCells(activeItems, activeCounts, boxItems, boxCounts);
					await PersistActiveRowsAsync(connection, transaction, userId, characterId, activeItems, activeRowIds, potions);
					await PersistStorageRowsAsync(connection, transaction, userId, boxItems, boxRowIds, potions);
					await EnsureUniqueNonPotionStorageSlotsAsync(connection, transaction, userId);
					await transaction.CommitAsync();
					Log.Ok("shop", "distribución de inventario guardada (uid={0}, char={1})", userId, characterId);
					flag = true;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "SaveInventoryLayoutAsync({0},{1}): {2}", userId, characterId, ex.Message);
			return false;
		}
	}

	private static async Task PersistActiveRowsAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int characterId, IReadOnlyList<int> items, IReadOnlyList<int> rowIds, PotionCells potions)
	{
		for (int slot = 0; slot < items.Count && slot < 23; slot++)
		{
			int num = items[slot];
			if (num == 0)
			{
				continue;
			}
			if (IsPotionItem(num))
			{
				if (!(await AssignPotionRowsAsync(connection, transaction, userId, characterId, slot, num, potions.Limit(active: true, slot))))
				{
					throw new InvalidOperationException($"Item ativo ausente no slot {slot}.");
				}
				continue;
			}
			MySqlCommand command = new MySqlCommand("UPDATE useriteminfo SET characterid=@char,slot=@slot WHERE id=@row AND userid=@u", connection, transaction);
			try
			{
				command.Parameters.AddWithValue("@char", characterId);
				command.Parameters.AddWithValue("@slot", slot);
				command.Parameters.AddWithValue("@u", userId);
				command.Parameters.AddWithValue("@row", rowIds[slot]);
				if (await command.ExecuteNonQueryAsync() == 0)
				{
					throw new InvalidOperationException($"Item ativo ausente no slot {slot}.");
				}
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
		}
	}

	private static async Task PersistStorageRowsAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, IReadOnlyList<int> items, IReadOnlyList<int> rowIds, PotionCells potions)
	{
		for (int slot = 0; slot < items.Count && slot < 120; slot++)
		{
			int num = items[slot];
			if (num == 0)
			{
				continue;
			}
			if (IsPotionItem(num))
			{
				if (!(await AssignPotionRowsAsync(connection, transaction, userId, 0, slot, num, potions.Limit(active: false, slot))))
				{
					throw new InvalidOperationException($"Item de storage ausente no slot {slot}.");
				}
				continue;
			}
			MySqlCommand command = new MySqlCommand("UPDATE useriteminfo SET characterid=0,slot=@slot WHERE id=@row AND userid=@u", connection, transaction);
			try
			{
				command.Parameters.AddWithValue("@slot", slot);
				command.Parameters.AddWithValue("@u", userId);
				command.Parameters.AddWithValue("@row", rowIds[slot]);
				if (await command.ExecuteNonQueryAsync() == 0)
				{
					throw new InvalidOperationException($"Item de storage ausente no slot {slot}.");
				}
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
		}
	}

	private static bool IsPotionItem(int itemId)
	{
		if (itemId >= 12000)
		{
			return itemId <= 12999;
		}
		return false;
	}

	private static async Task<bool> AssignPotionRowsAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int characterId, int slot, int itemId, PotionLimit limit)
	{
		MySqlCommand command = new MySqlCommand("UPDATE useriteminfo SET characterid=@char,slot=@slot WHERE userid=@u AND itemid=@item AND characterid=0 AND slot=" + 119 + ((limit.Count > 0) ? (" ORDER BY id LIMIT " + limit.Count) : ""), connection, transaction);
		bool result;
		try
		{
			command.Parameters.AddWithValue("@char", characterId);
			command.Parameters.AddWithValue("@slot", slot);
			command.Parameters.AddWithValue("@u", userId);
			command.Parameters.AddWithValue("@item", itemId);
			result = await command.ExecuteNonQueryAsync() > 0 || limit.AlreadyPlaced;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task ResetPotionRowsAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int characterId)
	{
		MySqlCommand command = new MySqlCommand("UPDATE useriteminfo ui JOIN iteminfo def ON def.id=ui.itemid AND def.type=12 SET ui.characterid=0,ui.slot=119 WHERE ui.userid=@u AND (ui.characterid=0 OR ui.characterid=@char)", connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			command.Parameters.AddWithValue("@char", characterId);
			await command.ExecuteNonQueryAsync();
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private static async Task EnsureUniqueNonPotionStorageSlotsAsync(MySqlConnection connection, MySqlTransaction transaction, int userId)
	{
		MySqlCommand command = new MySqlCommand("SELECT ui.slot FROM useriteminfo ui JOIN iteminfo def ON def.id=ui.itemid AND def.type<>12 WHERE ui.userid=@u AND ui.characterid=0 GROUP BY ui.slot HAVING COUNT(*)>1 LIMIT 1", connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			if (await command.ExecuteScalarAsync() != null)
			{
				throw new InvalidOperationException("El layout criaria objetos no empilháveis en la mesma casilla del storage.");
			}
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private static async Task LockInventoryAsync(MySqlConnection connection, MySqlTransaction transaction, int userId)
	{
		MySqlCommand command = new MySqlCommand("SELECT id FROM useriteminfo WHERE userid=@u FOR UPDATE", connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			try
			{
				while (await reader.ReadAsync())
				{
				}
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private static async Task<StoredItem?> LoadStoredItemAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int rowId, int itemId)
	{
		MySqlCommand command = new MySqlCommand("SELECT id,slot,level,limittime FROM useriteminfo WHERE id=@id AND userid=@u AND characterid=0 AND itemid=@item FOR UPDATE", connection, transaction);
		StoredItem result;
		try
		{
			command.Parameters.AddWithValue("@id", rowId);
			command.Parameters.AddWithValue("@u", userId);
			command.Parameters.AddWithValue("@item", itemId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			StoredItem storedItem;
			try
			{
				storedItem = ((await reader.ReadAsync()) ? new StoredItem(reader.GetInt32(0), reader.GetInt32(1), reader.GetInt32(2), reader.GetInt32(3)) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = storedItem;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task DeleteInventoryItemAsync(MySqlConnection connection, MySqlTransaction transaction, int rowId, int userId)
	{
		MySqlCommand command = new MySqlCommand("DELETE FROM useriteminfo WHERE id=@id AND userid=@u", connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@id", rowId);
			command.Parameters.AddWithValue("@u", userId);
			if (await command.ExecuteNonQueryAsync() != 1)
			{
				throw new InvalidOperationException("Item cambió durante la transacción.");
			}
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	internal static async Task<int> InsertInventoryItemAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int itemId, int slot, int level = 0, int limitTime = 0, long exp = 0L, int periodStart = 0)
	{
		level = Math.Max(level, RecordLevel925.InitialLevel(itemId));
		MySqlCommand insert = new MySqlCommand("INSERT INTO useriteminfo(userid,characterid,itemid,item_sn,sn_type,level,limittime,periodstart,slot,exp) VALUES(@u,0,@item,0,3,@level,@limit,@start,@slot,@exp)", connection, transaction);
		int result;
		try
		{
			insert.Parameters.AddWithValue("@u", userId);
			insert.Parameters.AddWithValue("@item", itemId);
			insert.Parameters.AddWithValue("@level", level);
			insert.Parameters.AddWithValue("@limit", limitTime);
			insert.Parameters.AddWithValue("@start", (limitTime > 0) ? periodStart : 0);
			insert.Parameters.AddWithValue("@slot", slot);
			insert.Parameters.AddWithValue("@exp", exp);
			await insert.ExecuteNonQueryAsync();
			int rowId = checked((int)insert.LastInsertedId);
			MySqlCommand serial = new MySqlCommand("UPDATE useriteminfo SET item_sn=8000000+id WHERE id=@id", connection, transaction);
			int num;
			try
			{
				serial.Parameters.AddWithValue("@id", rowId);
				if (await serial.ExecuteNonQueryAsync() != 1)
				{
					throw new InvalidOperationException("Error al atribuir serial al objeto.");
				}
				num = rowId;
			}
			finally
			{
				if (serial != null)
				{
					await serial.DisposeAsync();
				}
			}
			result = num;
		}
		finally
		{
			if (insert != null)
			{
				await insert.DisposeAsync();
			}
		}
		return result;
	}

	private static int FindNextStorageSlot(int start, IReadOnlySet<int> occupied)
	{
		for (int i = Math.Max(0, start); i < 120; i++)
		{
			if (!occupied.Contains(i))
			{
				return i;
			}
		}
		throw new InvalidOperationException("Storage sin casilla libre.");
	}

	private static async Task<HashSet<int>> LoadStorageSlotsAsync(MySqlConnection connection, MySqlTransaction transaction, int userId)
	{
		HashSet<int> slots = new HashSet<int>();
		MySqlCommand command = new MySqlCommand("SELECT slot FROM useriteminfo WHERE userid=@u AND characterid=0 FOR UPDATE", connection, transaction);
		HashSet<int> result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			HashSet<int> hashSet;
			try
			{
				while (await reader.ReadAsync())
				{
					slots.Add(reader.GetInt32(0));
				}
				hashSet = slots;
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = hashSet;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task MigrateLegacyItemBoxAsync(MySqlConnection connection)
	{
		List<LegacyBoxItem> legacy = new List<LegacyBoxItem>();
		MySqlCommand read = new MySqlCommand("SELECT b.id,b.userid,b.itemid,IFNULL(b.limittime,0),b.level,b.boxslot,b.qslot,IFNULL(def.type,-1),(SELECT id FROM characterinfo ch WHERE ch.userid=b.userid AND ch.used=1 ORDER BY ch.id LIMIT 1) FROM itembox b LEFT JOIN iteminfo def ON def.id=b.itemid ORDER BY b.userid,b.id", connection);
		try
		{
			MySqlDataReader reader = await read.ExecuteReaderAsync();
			try
			{
				while (await reader.ReadAsync())
				{
					legacy.Add(new LegacyBoxItem(reader.GetInt32(0), reader.GetInt32(1), reader.GetInt32(2), checked((int)reader.GetInt64(3)), reader.GetInt32(4), reader.IsDBNull(5) ? null : new int?(reader.GetInt32(5)), reader.GetInt32(6), reader.GetInt32(7), (!reader.IsDBNull(8)) ? reader.GetInt32(8) : 0));
				}
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
		}
		finally
		{
			if (read != null)
			{
				await read.DisposeAsync();
			}
		}
		if (legacy.Count == 0)
		{
			return;
		}
		MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
		try
		{
			Dictionary<int, Dictionary<int, int>> storage = await LoadOccupiedStorageAsync(connection, transaction);
			foreach (LegacyBoxItem item in legacy)
			{
				int qSlot = item.QSlot;
				bool flag = qSlot >= 1 && qSlot <= 19 && item.ActiveCharacterId > 0;
				int num = (flag ? item.ActiveCharacterId : 0);
				int slot = (flag ? (item.QSlot - 1) : ResolveMigrationSlot(item, storage));
				int num2 = await InsertInventoryItemAsync(connection, transaction, item.UserId, item.ItemId, slot, item.Level, item.LimitTime, 0L);
				if (num > 0)
				{
					MySqlCommand equip = new MySqlCommand("UPDATE useriteminfo SET characterid=@char WHERE id=@id", connection, transaction);
					try
					{
						equip.Parameters.AddWithValue("@char", num);
						equip.Parameters.AddWithValue("@id", num2);
						await equip.ExecuteNonQueryAsync();
					}
					finally
					{
						if (equip != null)
						{
							await equip.DisposeAsync();
						}
					}
				}
				read = new MySqlCommand("DELETE FROM itembox WHERE id=@id", connection, transaction);
				try
				{
					read.Parameters.AddWithValue("@id", item.Id);
					if (await read.ExecuteNonQueryAsync() != 1)
					{
						throw new InvalidOperationException($"Itembox {item.Id} cambió durante la migración.");
					}
				}
				finally
				{
					if (read != null)
					{
						await read.DisposeAsync();
					}
				}
			}
			await transaction.CommitAsync();
			Log.Ok("db", "migración canónica: {0} fila(s) itembox -> useriteminfo", legacy.Count);
		}
		finally
		{
			if (transaction != null)
			{
				await transaction.DisposeAsync();
			}
		}
	}

	private static async Task<Dictionary<int, Dictionary<int, int>>> LoadOccupiedStorageAsync(MySqlConnection connection, MySqlTransaction transaction)
	{
		Dictionary<int, Dictionary<int, int>> occupied = new Dictionary<int, Dictionary<int, int>>();
		MySqlCommand command = new MySqlCommand("SELECT userid,slot,itemid FROM useriteminfo WHERE characterid=0 FOR UPDATE", connection, transaction);
		Dictionary<int, Dictionary<int, int>> result;
		try
		{
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			Dictionary<int, Dictionary<int, int>> dictionary2;
			try
			{
				while (await reader.ReadAsync())
				{
					int @int = reader.GetInt32(0);
					if (!occupied.TryGetValue(@int, out Dictionary<int, int> value))
					{
						value = (occupied[@int] = new Dictionary<int, int>());
					}
					value.TryAdd(reader.GetInt32(1), reader.GetInt32(2));
				}
				dictionary2 = occupied;
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = dictionary2;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static int ResolveMigrationSlot(LegacyBoxItem item, Dictionary<int, Dictionary<int, int>> storage)
	{
		if (!storage.TryGetValue(item.UserId, out Dictionary<int, int> value))
		{
			value = new Dictionary<int, int>();
			storage[item.UserId] = value;
		}
		int? boxSlot = item.BoxSlot;
		int num;
		if (boxSlot.HasValue)
		{
			int valueOrDefault = boxSlot.GetValueOrDefault();
			if (valueOrDefault >= 0 && valueOrDefault < 120)
			{
				num = item.BoxSlot.Value;
				goto IL_0058;
			}
		}
		num = -1;
		goto IL_0058;
		IL_0058:
		int num2 = num;
		if (num2 >= 0 && (!value.TryGetValue(num2, out var value2) || (item.Type == 12 && value2 == item.ItemId)))
		{
			value[num2] = item.ItemId;
			return num2;
		}
		for (int i = 0; i < 120; i++)
		{
			if (!value.ContainsKey(i))
			{
				value[i] = item.ItemId;
				return i;
			}
		}
		throw new InvalidOperationException($"Storage del usuario {item.UserId} excede 120 casillas.");
	}

	private static async Task NormalizeItemSerialsAsync(MySqlConnection connection)
	{
		MySqlCommand defaults = new MySqlCommand("UPDATE useriteminfo SET item_sn=8000000+id,sn_type=3 WHERE item_sn<=0 OR item_sn=8000", connection);
		try
		{
			await defaults.ExecuteNonQueryAsync();
		}
		finally
		{
			if (defaults != null)
			{
				await defaults.DisposeAsync();
			}
		}
		List<int> duplicateIds = new List<int>();
		defaults = new MySqlCommand("SELECT u.id FROM useriteminfo u JOIN (SELECT sn_type,item_sn,MIN(id) keep_id FROM useriteminfo GROUP BY sn_type,item_sn HAVING COUNT(*)>1) d ON d.sn_type=u.sn_type AND d.item_sn=u.item_sn WHERE u.id<>d.keep_id", connection);
		try
		{
			MySqlDataReader reader = await defaults.ExecuteReaderAsync();
			try
			{
				while (await reader.ReadAsync())
				{
					duplicateIds.Add(reader.GetInt32(0));
				}
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
		}
		finally
		{
			if (defaults != null)
			{
				await defaults.DisposeAsync();
			}
		}
		foreach (int item in duplicateIds)
		{
			defaults = new MySqlCommand("UPDATE useriteminfo SET item_sn=8000000+id,sn_type=3 WHERE id=@id", connection);
			try
			{
				defaults.Parameters.AddWithValue("@id", item);
				await defaults.ExecuteNonQueryAsync();
			}
			finally
			{
				if (defaults != null)
				{
					await defaults.DisposeAsync();
				}
			}
		}
	}

	public async Task<int> EnsureItemCatalogAsync(IReadOnlyList<ItemDef> items)
	{
		if (items.Count == 0)
		{
			return 0;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			int result;
			try
			{
				await connection.OpenAsync();
				int inserted = 0;
				for (int start = 0; start < items.Count; start += 200)
				{
					int num = Math.Min(200, items.Count - start);
					StringBuilder stringBuilder = new StringBuilder("INSERT INTO iteminfo (id,type,Class,level,shop,gold,cash,hit1,hit2,hit3,hit4,chit,ap,hp,maxcp,power) VALUES ");
					MySqlCommand command = new MySqlCommand
					{
						Connection = connection
					};
					try
					{
						for (int i = 0; i < num; i++)
						{
							if (i > 0)
							{
								stringBuilder.Append(',');
							}
							StringBuilder stringBuilder2 = stringBuilder;
							StringBuilder.AppendInterpolatedStringHandler handler = new StringBuilder.AppendInterpolatedStringHandler(58, 13, stringBuilder2);
							handler.AppendLiteral("(@i");
							handler.AppendFormatted(i);
							handler.AppendLiteral(",@t");
							handler.AppendFormatted(i);
							handler.AppendLiteral(",@c");
							handler.AppendFormatted(i);
							handler.AppendLiteral(",@l");
							handler.AppendFormatted(i);
							handler.AppendLiteral(",@s");
							handler.AppendFormatted(i);
							handler.AppendLiteral(",");
							handler.AppendLiteral("@g");
							handler.AppendFormatted(i);
							handler.AppendLiteral(",@k");
							handler.AppendFormatted(i);
							handler.AppendLiteral(",@h1_");
							handler.AppendFormatted(i);
							handler.AppendLiteral(",@h2_");
							handler.AppendFormatted(i);
							handler.AppendLiteral(",@h3_");
							handler.AppendFormatted(i);
							handler.AppendLiteral(",");
							handler.AppendLiteral("@h4_");
							handler.AppendFormatted(i);
							handler.AppendLiteral(",@ch_");
							handler.AppendFormatted(i);
							handler.AppendLiteral(",@ap_");
							handler.AppendFormatted(i);
							handler.AppendLiteral(",0,0,0)");
							stringBuilder2.Append(ref handler);
							ItemDef itemDef = items[start + i];
							command.Parameters.AddWithValue($"@i{i}", itemDef.Id);
							command.Parameters.AddWithValue($"@t{i}", (int)itemDef.Type);
							command.Parameters.AddWithValue($"@c{i}", (int)itemDef.Class);
							command.Parameters.AddWithValue($"@l{i}", (int)itemDef.Level);
							command.Parameters.AddWithValue($"@s{i}", (int)itemDef.Shop);
							command.Parameters.AddWithValue($"@g{i}", itemDef.Gold);
							command.Parameters.AddWithValue($"@k{i}", itemDef.Cash);
							command.Parameters.AddWithValue($"@h1_{i}", itemDef.Hit1);
							command.Parameters.AddWithValue($"@h2_{i}", itemDef.Hit2);
							command.Parameters.AddWithValue($"@h3_{i}", itemDef.Hit3);
							command.Parameters.AddWithValue($"@h4_{i}", itemDef.Hit4);
							command.Parameters.AddWithValue($"@ch_{i}", itemDef.CHit);
							command.Parameters.AddWithValue($"@ap_{i}", itemDef.Ap);
						}
						stringBuilder.Append(" ON DUPLICATE KEY UPDATE type=VALUES(type),Class=VALUES(Class),level=VALUES(level),shop=VALUES(shop),gold=VALUES(gold),cash=VALUES(cash)");
						command.CommandText = stringBuilder.ToString();
						int num2 = inserted;
						inserted = num2 + await command.ExecuteNonQueryAsync();
					}
					finally
					{
						if (command != null)
						{
							await command.DisposeAsync();
						}
					}
				}
				result = inserted;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "EnsureItemCatalogAsync({0}): {1}", items.Count, ex.Message);
			return 0;
		}
	}

	public async Task<int> UpdateItemSetCompositionAsync(IReadOnlyList<ItemDef> sets)
	{
		if (sets.Count == 0)
		{
			return 0;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			int result;
			try
			{
				await connection.OpenAsync();
				int updated = 0;
				foreach (ItemDef set in sets)
				{
					MySqlCommand command = new MySqlCommand("UPDATE iteminfo SET hit1=@h1,hit2=@h2,hit3=@h3,hit4=@h4,chit=@ch,ap=@ap WHERE id=@id AND type=10", connection);
					try
					{
						command.Parameters.AddWithValue("@h1", set.Hit1);
						command.Parameters.AddWithValue("@h2", set.Hit2);
						command.Parameters.AddWithValue("@h3", set.Hit3);
						command.Parameters.AddWithValue("@h4", set.Hit4);
						command.Parameters.AddWithValue("@ch", set.CHit);
						command.Parameters.AddWithValue("@ap", set.Ap);
						command.Parameters.AddWithValue("@id", set.Id);
						int num = updated;
						updated = num + await command.ExecuteNonQueryAsync();
					}
					finally
					{
						if (command != null)
						{
							await command.DisposeAsync();
						}
					}
				}
				result = updated;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "UpdateItemSetCompositionAsync({0}): {1}", sets.Count, ex.Message);
			return 0;
		}
	}

	public async Task<bool?> ChangeItemClassAsync(ItemChangeCommand request)
	{
		if (request.UserId <= 0 || request.Consumable.Id <= 0 || request.Target.Id <= 0 || request.Consumable.Id == request.Target.Id || request.NewItemId <= 0)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool? flag;
				try
				{
					StoredItem consumable = await LoadStoredItemAsync(connection, transaction, request.UserId, request.Consumable.Id, request.Consumable.ItemId);
					StoredItem target = await LoadStoredItemAsync(connection, transaction, request.UserId, request.Target.Id, request.Target.ItemId);
					MySqlCommand clock = new MySqlCommand("SELECT ((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))", connection, transaction);
					long now;
					try
					{
						now = Convert.ToInt64(await clock.ExecuteScalarAsync());
					}
					finally
					{
						if (clock != null)
						{
							await clock.DisposeAsync();
						}
					}
					if (consumable == null || target == null || InventoryTimeRules.IsExpired(consumable.LimitTime, now) || InventoryTimeRules.IsExpired(target.LimitTime, now))
					{
						await transaction.RollbackAsync();
						flag = false;
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, consumable.Id, request.UserId);
						if (await ExecuteCountAsync(connection, transaction, "UPDATE useriteminfo SET itemid=@new,appearance=0 WHERE id=@row AND userid=@u AND characterid=0 AND itemid=@old", ("@new", request.NewItemId), ("@row", target.Id), ("@u", request.UserId), ("@old", request.Target.ItemId)) != 1)
						{
							throw new InvalidOperationException("Objeto cambió durante la transacción.");
						}
						await transaction.CommitAsync();
						Log.Ok("shop", "Item Change: user={0} fila={1} {2} -> {3} (consumible fila {4})", request.UserId, target.Id, request.Target.ItemId, request.NewItemId, consumable.Id);
						flag = true;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "ChangeItemClassAsync(user={0}, fila={1}): {2}", request.UserId, request.Target.Id, ex.Message);
			return null;
		}
	}

	private static async Task EnsureKillRankingSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "CREATE TABLE IF NOT EXISTS character_kill_ranking ( charid INT NOT NULL PRIMARY KEY, total_kills INT UNSIGNED NOT NULL DEFAULT 0, kill_day DATE NULL, today_kills INT UNSIGNED NOT NULL DEFAULT 0, daily_max INT UNSIGNED NOT NULL DEFAULT 0, prev_total_rank INT UNSIGNED NOT NULL DEFAULT 0, prev_daily_rank INT UNSIGNED NOT NULL DEFAULT 0, KEY ix_kill_total (total_kills), KEY ix_kill_daily (daily_max)) ENGINE=InnoDB");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS kill_ranking_state ( id TINYINT NOT NULL PRIMARY KEY, snapshot_day DATE NOT NULL) ENGINE=InnoDB");
	}

	public async Task<KillRanking?> RecordHumanKillAsync(int characterId, DateOnly today)
	{
		if (characterId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			KillRanking? result;
			try
			{
				await connection.OpenAsync();
				await EnsureKillSnapshotAsync(connection, today);
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.ReadCommitted);
				try
				{
					await ExecuteAsync(connection, transaction, "INSERT IGNORE INTO character_kill_ranking(charid) VALUES(@c)", ("@c", characterId));
					MySqlCommand command = new MySqlCommand("SELECT total_kills,kill_day,today_kills,daily_max FROM character_kill_ranking WHERE charid=@c FOR UPDATE", connection, transaction);
					KillTally tally;
					try
					{
						command.Parameters.AddWithValue("@c", characterId);
						MySqlDataReader reader = await command.ExecuteReaderAsync();
						try
						{
							await reader.ReadAsync();
							tally = ReadTally(reader, 0);
						}
						finally
						{
							if (reader != null)
							{
								await reader.DisposeAsync();
							}
						}
					}
					finally
					{
						if (command != null)
						{
							await command.DisposeAsync();
						}
					}
					tally = tally.Credit(today);
					await ExecuteAsync(connection, transaction, "UPDATE character_kill_ranking SET total_kills=@t,kill_day=@d,today_kills=@k,daily_max=@m WHERE charid=@c", ("@t", tally.TotalKills), ("@d", today.ToDateTime(TimeOnly.MinValue)), ("@k", tally.DayKills), ("@m", tally.DailyMax), ("@c", characterId));
					await transaction.CommitAsync();
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = (await QueryKillRankingsAsync(connection, new int[1] { characterId }, today)).GetValueOrDefault(characterId);
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("kills", "RecordHumanKillAsync(char={0}): {1}", characterId, ex.Message);
			return null;
		}
	}

	public async Task<IReadOnlyDictionary<int, KillRanking>?> LoadKillRankingsAsync(IReadOnlyCollection<int> characterIds, DateOnly today)
	{
		int[] ids = characterIds.Where((int id) => id > 0).Distinct().ToArray();
		if (ids.Length == 0)
		{
			return new Dictionary<int, KillRanking>();
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			IReadOnlyDictionary<int, KillRanking> result;
			try
			{
				await connection.OpenAsync();
				await EnsureKillSnapshotAsync(connection, today);
				result = await QueryKillRankingsAsync(connection, ids, today);
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("kills", "LoadKillRankingsAsync({0}): {1}", string.Join(",", ids), ex.Message);
			return null;
		}
	}

	private static async Task<Dictionary<int, KillRanking>> QueryKillRankingsAsync(MySqlConnection connection, IReadOnlyList<int> ids, DateOnly today)
	{
		Dictionary<int, KillRanking> result = ids.ToDictionary((int id) => id, (int _) => default(KillRanking));
		string text = string.Join(",", ids.Select((int _, int index) => "@id" + index));
		MySqlCommand command = new MySqlCommand("SELECT k.charid,k.total_kills,k.kill_day,k.today_kills,k.daily_max,k.prev_total_rank,k.prev_daily_rank, c.auth NOT IN (2,10,52) AS ranked, (SELECT COUNT(*) FROM character_kill_ranking o JOIN characterinfo oc ON oc.id=o.charid  WHERE oc.auth NOT IN (2,10,52) AND o.total_kills>k.total_kills) AS ahead_total, (SELECT COUNT(*) FROM character_kill_ranking o JOIN characterinfo oc ON oc.id=o.charid  WHERE oc.auth NOT IN (2,10,52) AND o.daily_max>k.daily_max) AS ahead_daily FROM character_kill_ranking k JOIN characterinfo c ON c.id=k.charid WHERE k.charid IN (" + text + ")", connection);
		Dictionary<int, KillRanking> result2;
		try
		{
			for (int i = 0; i < ids.Count; i++)
			{
				command.Parameters.AddWithValue("@id" + i, ids[i]);
			}
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			Dictionary<int, KillRanking> dictionary;
			try
			{
				while (await reader.ReadAsync())
				{
					KillTally killTally = ReadTally(reader, 1);
					bool flag = reader.GetInt64(7) != 0;
					result[reader.GetInt32(0)] = checked(new KillRanking(killTally.TotalKills, flag ? KillRankingRules.Rank(killTally.TotalKills, (int)reader.GetInt64(8)) : 0u, flag ? reader.GetUInt32(5) : 0u, killTally.TodayKills(today), killTally.DailyMax, flag ? KillRankingRules.Rank(killTally.DailyMax, (int)reader.GetInt64(9)) : 0u, flag ? reader.GetUInt32(6) : 0u));
				}
				dictionary = result;
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result2 = dictionary;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result2;
	}

	private static KillTally ReadTally(MySqlDataReader reader, int first)
	{
		return new KillTally(reader.GetUInt32(first), reader.IsDBNull(first + 1) ? null : new DateOnly?(DateOnly.FromDateTime(reader.GetDateTime(first + 1))), reader.GetUInt32(first + 2), reader.GetUInt32(first + 3));
	}

	private async Task EnsureKillSnapshotAsync(MySqlConnection connection, DateOnly today)
	{
		if (_killSnapshotDay >= today)
		{
			return;
		}
		MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.ReadCommitted);
		try
		{
			await ExecuteAsync(connection, transaction, "INSERT IGNORE INTO kill_ranking_state(id,snapshot_day) VALUES(1,'1970-01-01')");
			MySqlCommand command = new MySqlCommand("SELECT snapshot_day FROM kill_ranking_state WHERE id=1 FOR UPDATE", connection, transaction);
			DateOnly done;
			try
			{
				done = DateOnly.FromDateTime((DateTime)(await command.ExecuteScalarAsync()));
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
			if (done < today)
			{
				await ExecuteAsync(connection, transaction, "UPDATE character_kill_ranking k LEFT JOIN (SELECT o.charid, RANK() OVER (ORDER BY o.total_kills DESC) AS r   FROM character_kill_ranking o JOIN characterinfo oc ON oc.id=o.charid   WHERE oc.auth NOT IN (2,10,52) AND o.total_kills>0) t ON t.charid=k.charid LEFT JOIN (SELECT o.charid, RANK() OVER (ORDER BY o.daily_max DESC) AS r   FROM character_kill_ranking o JOIN characterinfo oc ON oc.id=o.charid   WHERE oc.auth NOT IN (2,10,52) AND o.daily_max>0) d ON d.charid=k.charid SET k.prev_total_rank=COALESCE(t.r,0), k.prev_daily_rank=COALESCE(d.r,0)");
				await ExecuteAsync(connection, transaction, "UPDATE kill_ranking_state SET snapshot_day=@d WHERE id=1", ("@d", today.ToDateTime(TimeOnly.MinValue)));
				Log.Info("kills", "puestos de Kill Ranking del día anterior fijados ({0:yyyy-MM-dd})", today);
			}
			await transaction.CommitAsync();
			_killSnapshotDay = today;
		}
		finally
		{
			if (transaction != null)
			{
				await transaction.DisposeAsync();
			}
		}
	}

	private static async Task EnsureLadderSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "CREATE TABLE IF NOT EXISTS ladder_record (character_id INT NOT NULL,level TINYINT UNSIGNED NOT NULL DEFAULT 1,points INT UNSIGNED NOT NULL DEFAULT 0,wins SMALLINT UNSIGNED NOT NULL DEFAULT 0,losses SMALLINT UNSIGNED NOT NULL DEFAULT 0,draws SMALLINT UNSIGNED NOT NULL DEFAULT 0,disconnects SMALLINT UNSIGNED NOT NULL DEFAULT 0,streak SMALLINT NOT NULL DEFAULT 0,updated_at DATETIME(6) NOT NULL,PRIMARY KEY(character_id),KEY ix_ladder_points(points)) ENGINE=InnoDB");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS ladder_match_ledger (match_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,character_id INT NOT NULL,outcome TINYINT UNSIGNED NOT NULL,points_before INT UNSIGNED NOT NULL,points_after INT UNSIGNED NOT NULL,created_at DATETIME(6) NOT NULL,PRIMARY KEY(match_id,character_id)) ENGINE=InnoDB");
	}

	public async Task<IReadOnlyDictionary<int, LadderRecord>> LoadLadderAsync(IEnumerable<int> characterIds)
	{
		int[] ids = characterIds.Where((int id) => id > 0).Distinct().ToArray();
		Dictionary<int, LadderRecord> records = ids.ToDictionary((int id) => id, (int _) => LadderRecord.New);
		if (ids.Length == 0)
		{
			return records;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			try
			{
				await connection.OpenAsync();
				string text = string.Join(",", ids.Select((int _, int index) => "@c" + index));
				MySqlCommand command = new MySqlCommand("SELECT r.character_id," + Prefixed("r.") + "," + RankingSql("r") + " FROM ladder_record r WHERE r.character_id IN (" + text + ")", connection);
				try
				{
					for (int i = 0; i < ids.Length; i++)
					{
						command.Parameters.AddWithValue("@c" + i, ids[i]);
					}
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					try
					{
						while (await reader.ReadAsync())
						{
							records[reader.GetInt32(0)] = ReadLadder(reader, 1);
						}
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadLadderAsync: {0}", ex.Message);
		}
		return records;
	}

	public async Task<IReadOnlyDictionary<int, LadderRecord>?> SettleLadderAsync(Guid matchId, IReadOnlyList<(int CharacterId, LadderOutcome Outcome)> results)
	{
		if (matchId == Guid.Empty || results.Count == 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			IReadOnlyDictionary<int, LadderRecord> result2;
			try
			{
				await connection.OpenAsync();
				List<int> settled = new List<int>();
				MySqlTransaction transaction = await connection.BeginTransactionAsync();
				try
				{
					foreach (var item in from result in results
						where result.CharacterId > 0
						group result by result.CharacterId into @group
						select @group.First())
					{
						int characterId = item.CharacterId;
						LadderOutcome outcome = item.Outcome;
						LadderRecord before = await ReadLadderForUpdateAsync(connection, transaction, characterId);
						LadderRecord after = LadderRules.Apply(before, outcome);
						if (await InsertLadderLedgerAsync(connection, transaction, matchId, characterId, outcome, before.Points, after.Points))
						{
							await WriteLadderAsync(connection, transaction, characterId, after);
							settled.Add(characterId);
						}
					}
					await transaction.CommitAsync();
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				if (settled.Count == 0)
				{
					result2 = new Dictionary<int, LadderRecord>();
				}
				else
				{
					IReadOnlyDictionary<int, LadderRecord> loaded = await LoadLadderAsync(settled);
					result2 = settled.ToDictionary((int id) => id, (int id) => loaded[id]);
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result2;
		}
		catch (Exception ex)
		{
			Log.Error("db", "SettleLadderAsync({0}): {1}", matchId, ex.Message);
			return null;
		}
	}

	private static string Prefixed(string prefix)
	{
		string prefix2 = prefix;
		return string.Join(",", from column in "level,points,wins,losses,draws,disconnects,streak".Split(',')
			select prefix2 + column);
	}

	private static string RankingSql(string alias)
	{
		return $"IF({alias}.wins+{alias}.losses+{alias}.draws=0,0,1+(SELECT COUNT(*) FROM ladder_record o WHERE o.points>{alias}.points AND o.wins+o.losses+o.draws>0))";
	}

	private static LadderRecord ReadLadder(MySqlDataReader reader, int first, bool withRanking = true)
	{
		return new LadderRecord((byte)Math.Clamp(Convert.ToInt32(reader.GetValue(first)), 1, 20), (uint)Math.Clamp(Convert.ToInt64(reader.GetValue(first + 1)), 0L, LadderRules.MaxPoints), (ushort)Convert.ToInt32(reader.GetValue(first + 2)), (ushort)Convert.ToInt32(reader.GetValue(first + 3)), (ushort)Convert.ToInt32(reader.GetValue(first + 4)), (ushort)Convert.ToInt32(reader.GetValue(first + 5)), (short)Convert.ToInt32(reader.GetValue(first + 6)), (uint)(withRanking ? Math.Clamp(Convert.ToInt64(reader.GetValue(first + 7)), 0L, 4294967295L) : 0u));
	}

	private static async Task<LadderRecord> ReadLadderForUpdateAsync(MySqlConnection connection, MySqlTransaction transaction, int characterId)
	{
		MySqlCommand command = new MySqlCommand("SELECT level,points,wins,losses,draws,disconnects,streak FROM ladder_record WHERE character_id=@id FOR UPDATE", connection, transaction);
		LadderRecord result;
		try
		{
			command.Parameters.AddWithValue("@id", characterId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			LadderRecord ladderRecord;
			try
			{
				ladderRecord = ((await reader.ReadAsync()) ? ReadLadder(reader, 0, withRanking: false) : LadderRecord.New);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = ladderRecord;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<bool> InsertLadderLedgerAsync(MySqlConnection connection, MySqlTransaction transaction, Guid matchId, int characterId, LadderOutcome outcome, uint before, uint after)
	{
		MySqlCommand insert = new MySqlCommand("INSERT IGNORE INTO ladder_match_ledger (match_id,character_id,outcome,points_before,points_after,created_at) VALUES(@match,@char,@outcome,@before,@after,UTC_TIMESTAMP(6))", connection, transaction);
		bool result;
		try
		{
			insert.Parameters.AddWithValue("@match", matchId.ToString("N"));
			insert.Parameters.AddWithValue("@char", characterId);
			insert.Parameters.AddWithValue("@outcome", (byte)outcome);
			insert.Parameters.AddWithValue("@before", before);
			insert.Parameters.AddWithValue("@after", after);
			result = await insert.ExecuteNonQueryAsync() == 1;
		}
		finally
		{
			if (insert != null)
			{
				await insert.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task WriteLadderAsync(MySqlConnection connection, MySqlTransaction transaction, int characterId, LadderRecord record)
	{
		MySqlCommand upsert = new MySqlCommand("INSERT INTO ladder_record (character_id,level,points,wins,losses,draws,disconnects,streak,updated_at) VALUES(@id,@level,@points,@wins,@losses,@draws,@disconnects,@streak,UTC_TIMESTAMP(6)) ON DUPLICATE KEY UPDATE level=VALUES(level),points=VALUES(points),wins=VALUES(wins),losses=VALUES(losses),draws=VALUES(draws),disconnects=VALUES(disconnects),streak=VALUES(streak),updated_at=VALUES(updated_at)", connection, transaction);
		try
		{
			upsert.Parameters.AddWithValue("@id", characterId);
			upsert.Parameters.AddWithValue("@level", record.Level);
			upsert.Parameters.AddWithValue("@points", record.Points);
			upsert.Parameters.AddWithValue("@wins", record.Wins);
			upsert.Parameters.AddWithValue("@losses", record.Losses);
			upsert.Parameters.AddWithValue("@draws", record.Draws);
			upsert.Parameters.AddWithValue("@disconnects", record.Disconnects);
			upsert.Parameters.AddWithValue("@streak", record.Streak);
			await upsert.ExecuteNonQueryAsync();
		}
		finally
		{
			if (upsert != null)
			{
				await upsert.DisposeAsync();
			}
		}
	}

	private static async Task EnsureLetterAlphabetSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "CREATE TABLE IF NOT EXISTS letter_event_state (id TINYINT UNSIGNED NOT NULL PRIMARY KEY,alphabet VARCHAR(300) NOT NULL,changed DATETIME NOT NULL)");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS letter_event_backup (id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,saved DATETIME NOT NULL,alphabet_before VARCHAR(300) NOT NULL,alphabet_after VARCHAR(300) NOT NULL,userid INT NOT NULL,eventpoint INT NOT NULL,eventletters INT UNSIGNED NOT NULL,eventword0 SMALLINT UNSIGNED NOT NULL,eventword1 SMALLINT UNSIGNED NOT NULL,eventword2 SMALLINT UNSIGNED NOT NULL,KEY ix_userid (userid))");
	}

	public async Task<(bool Ok, string? Alphabet)> LoadLetterAlphabetAsync()
	{
		_ = 3;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			(bool Ok, string? Alphabet) result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT alphabet FROM letter_event_state WHERE id=1", connection);
				(bool Ok, string? Alphabet) tuple;
				try
				{
					tuple = (Ok: true, Alphabet: (await command.ExecuteScalarAsync()) as string);
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = tuple;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "LoadLetterAlphabetAsync: {0}", ex.Message);
			return (Ok: false, Alphabet: null);
		}
	}

	public async Task<int> ChangeLetterAlphabetAsync(string before, string after, bool resetAccounts)
	{
		_ = 7;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			int result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync();
				int num;
				try
				{
					int affected = 0;
					if (resetAccounts)
					{
						affected = await ExecuteCountAsync(connection, transaction, "INSERT INTO letter_event_backup (saved,alphabet_before,alphabet_after,userid,eventpoint,eventletters,eventword0,eventword1,eventword2) SELECT NOW(),@b,@a,id,eventpoint,eventletters,eventword0,eventword1,eventword2 FROM usergameinfo WHERE eventpoint<>0 OR eventletters<>0 OR eventword0<>0 OR eventword1<>0 OR eventword2<>0", ("@b", before), ("@a", after));
						await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET eventpoint=0,eventletters=0,eventword0=0,eventword1=0,eventword2=0");
					}
					await ExecuteCountAsync(connection, transaction, "INSERT INTO letter_event_state (id,alphabet,changed) VALUES (1,@a,NOW()) ON DUPLICATE KEY UPDATE alphabet=@a,changed=NOW()", ("@a", after));
					await transaction.CommitAsync();
					num = affected;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "ChangeLetterAlphabetAsync: {0}", ex.Message);
			return -1;
		}
	}

	public async Task<LetterState?> LoadLetterStateAsync(int userId)
	{
		_ = 2;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			LetterState? result;
			try
			{
				await connection.OpenAsync();
				result = await LetterStateInAsync(connection, null, userId);
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "LoadLetterStateAsync({0}): {1}", userId, ex.Message);
			return null;
		}
	}

	public async Task<LetterState?> CollectLetterAsync(int userId, Func<LetterState, LetterState> collect)
	{
		if (userId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			LetterState? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				LetterState? letterState2;
				try
				{
					LetterState? letterState = await LetterStateInAsync(connection, transaction, userId, forUpdate: true);
					if (!letterState.HasValue)
					{
						await transaction.RollbackAsync();
						letterState2 = null;
					}
					else
					{
						LetterState next = collect(letterState.Value);
						await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET eventpoint=@p, eventletters=@l, eventword0=@w0, eventword1=@w1, eventword2=@w2 WHERE id=@u", ("@p", next.Points), ("@l", next.Letters), ("@w0", next.Word0), ("@w1", next.Word1), ("@w2", next.Word2), ("@u", userId));
						await transaction.CommitAsync();
						letterState2 = next;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = letterState2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "CollectLetterAsync({0}): {1}", userId, ex.Message);
			return null;
		}
	}

	private static async Task<LetterState?> LetterStateInAsync(MySqlConnection connection, MySqlTransaction? transaction, int userId, bool forUpdate = false)
	{
		MySqlCommand command = new MySqlCommand("SELECT eventpoint, eventletters, eventword0, eventword1, eventword2 FROM usergameinfo WHERE id=@u" + (forUpdate ? " FOR UPDATE" : ""), connection, transaction);
		LetterState? result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			LetterState? letterState;
			try
			{
				letterState = ((await reader.ReadAsync()) ? new LetterState?(new LetterState((uint)Math.Max(0, reader.GetInt32(0)), reader.GetUInt32(1), reader.GetUInt16(2), reader.GetUInt16(3), reader.GetUInt16(4))) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = letterState;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task EnsureLimitedSaleSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "CREATE TABLE IF NOT EXISTS limitedsalesold (salestart DATETIME NOT NULL, itemid INT NOT NULL, sold INT NOT NULL DEFAULT 0, PRIMARY KEY (salestart, itemid)) ENGINE=InnoDB");
	}

	public async Task<Dictionary<int, int>> LoadLimitedSaleSoldAsync(DateTime saleStart)
	{
		Dictionary<int, int> sold = new Dictionary<int, int>();
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT itemid,sold FROM limitedsalesold WHERE salestart=@start", connection);
				try
				{
					command.Parameters.AddWithValue("@start", saleStart);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					try
					{
						while (await reader.ReadAsync())
						{
							sold[reader.GetInt32(0)] = reader.GetInt32(1);
						}
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadLimitedSaleSoldAsync: {0}", ex.Message);
		}
		return sold;
	}

	private static async Task<int> ClaimLimitedSaleUnitAsync(MySqlConnection connection, MySqlTransaction transaction, LimitedSaleClaim claim)
	{
		MySqlCommand seed = new MySqlCommand("INSERT IGNORE INTO limitedsalesold(salestart,itemid,sold) VALUES(@start,@item,0)", connection, transaction);
		try
		{
			AddClaim(seed, claim);
			await seed.ExecuteNonQueryAsync();
		}
		finally
		{
			if (seed != null)
			{
				await seed.DisposeAsync();
			}
		}
		MySqlCommand update = new MySqlCommand("UPDATE limitedsalesold SET sold=sold+1 WHERE salestart=@start AND itemid=@item AND sold<@quantity", connection, transaction);
		int result;
		try
		{
			AddClaim(update, claim);
			update.Parameters.AddWithValue("@quantity", claim.Quantity);
			if (await update.ExecuteNonQueryAsync() != 1)
			{
				result = -1;
			}
			else
			{
				MySqlCommand read = new MySqlCommand("SELECT sold FROM limitedsalesold WHERE salestart=@start AND itemid=@item", connection, transaction);
				int num;
				try
				{
					AddClaim(read, claim);
					int quantity = claim.Quantity;
					num = quantity - Convert.ToInt32(await read.ExecuteScalarAsync());
				}
				finally
				{
					if (read != null)
					{
						await read.DisposeAsync();
					}
				}
				result = num;
			}
		}
		finally
		{
			if (update != null)
			{
				await update.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<int> InsertLimitedSalePresentAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int itemId)
	{
		MySqlCommand insert = new MySqlCommand("INSERT INTO pendingpresents(present_id,user_id,added_time,sender_char,note,posted) VALUES(@item,@u,NOW(),@sender,@note,1)", connection, transaction);
		int result;
		try
		{
			insert.Parameters.AddWithValue("@item", itemId);
			insert.Parameters.AddWithValue("@u", userId);
			insert.Parameters.AddWithValue("@sender", "Venta limitada");
			insert.Parameters.AddWithValue("@note", "Compra de la venta limitada");
			await insert.ExecuteNonQueryAsync();
			int pendingId = checked((int)insert.LastInsertedId);
			await ExecuteCountAsync(connection, transaction, "INSERT INTO logpresent(pending_id,present_id,sender_id,user_id,present_time) VALUES(@pending,@item,@u,@u,NOW())", ("@pending", pendingId), ("@item", itemId), ("@u", userId));
			result = pendingId;
		}
		finally
		{
			if (insert != null)
			{
				await insert.DisposeAsync();
			}
		}
		return result;
	}

	private static void AddClaim(MySqlCommand command, LimitedSaleClaim claim)
	{
		command.Parameters.AddWithValue("@start", claim.SaleStart);
		command.Parameters.AddWithValue("@item", claim.ItemId);
	}

	private static Task EnsureLoginRewardSchemaAsync(MySqlConnection connection)
	{
		return Exec(connection, "CREATE TABLE IF NOT EXISTS loginreward (userid INT NOT NULL PRIMARY KEY, minutes INT NOT NULL DEFAULT 0, ready INT NOT NULL DEFAULT 0)");
	}

	public async Task<LoginGauge?> AdvanceLoginGaugeAsync(int userId, bool tick, bool resetProgress = false)
	{
		if (userId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			LoginGauge? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				LoginGauge? loginGauge;
				try
				{
					LoginGauge gauge = await LockLoginGaugeAsync(connection, transaction, userId);
					if (resetProgress && gauge.Minutes != 0)
					{
						gauge = gauge with
						{
							Minutes = 0
						};
						await SaveLoginGaugeAsync(connection, transaction, userId, gauge);
					}
					if (tick)
					{
						gauge = LoginRewardRules.Tick(gauge);
						await SaveLoginGaugeAsync(connection, transaction, userId, gauge);
					}
					await transaction.CommitAsync();
					loginGauge = gauge;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = loginGauge;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("login", "AdvanceLoginGaugeAsync(user={0}): {1}", userId, ex.Message);
			return null;
		}
	}

	public async Task<LoginRewardClaim?> ClaimLoginRewardAsync(int userId, int roll)
	{
		if (userId <= 0)
		{
			return null;
		}
		checked
		{
			try
			{
				MySqlConnection connection = new MySqlConnection(_conn);
				LoginRewardClaim result;
				try
				{
					await connection.OpenAsync();
					MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
					LoginRewardClaim loginRewardClaim;
					try
					{
						LoginGauge gauge = await LockLoginGaugeAsync(connection, transaction, userId);
						if (gauge.Ready <= 0)
						{
							loginRewardClaim = new LoginRewardClaim(Claimed: false, default(LoginPrize), gauge, 0u, 0u);
						}
						else
						{
							LoginPrize prize = LoginRewardRules.Prize(LoginRewardRules.Tier(gauge.Ready), roll);
							gauge = new LoginGauge(0, 0);
							await SaveLoginGaugeAsync(connection, transaction, userId, gauge);
							switch (prize.Kind)
							{
							case LoginPrizeKind.Gold:
								await ExecuteAsync(connection, transaction, "UPDATE usergameinfo SET gold=gold+@a WHERE id=@u", ("@a", prize.Amount), ("@u", userId));
								break;
							case LoginPrizeKind.EventPoints:
								await ExecuteAsync(connection, transaction, "UPDATE usergameinfo SET eventpoint=eventpoint+@a WHERE id=@u", ("@a", prize.Amount), ("@u", userId));
								break;
							default:
								await InsertPackagePresentAsync(connection, transaction, userId, prize.ItemId);
								break;
							}
							MySqlCommand balances = new MySqlCommand("SELECT gold,eventpoint FROM usergameinfo WHERE id=@u", connection, transaction);
							uint gold;
							uint points;
							try
							{
								balances.Parameters.AddWithValue("@u", userId);
								MySqlDataReader reader = await balances.ExecuteReaderAsync();
								try
								{
									await reader.ReadAsync();
									gold = (uint)Math.Max(0L, reader.GetInt64(0));
									points = (uint)Math.Max(0L, reader.GetInt64(1));
								}
								finally
								{
									if (reader != null)
									{
										await reader.DisposeAsync();
									}
								}
							}
							finally
							{
								if (balances != null)
								{
									await balances.DisposeAsync();
								}
							}
							await transaction.CommitAsync();
							loginRewardClaim = new LoginRewardClaim(Claimed: true, prize, gauge, gold, points);
						}
					}
					finally
					{
						if (transaction != null)
						{
							await transaction.DisposeAsync();
						}
					}
					result = loginRewardClaim;
				}
				finally
				{
					if (connection != null)
					{
						await connection.DisposeAsync();
					}
				}
				return result;
			}
			catch (Exception ex)
			{
				Log.Error("login", "ClaimLoginRewardAsync(user={0}): {1}", userId, ex.Message);
				return null;
			}
		}
	}

	private static async Task<LoginGauge> LockLoginGaugeAsync(MySqlConnection connection, MySqlTransaction transaction, int userId)
	{
		await ExecuteAsync(connection, transaction, "INSERT IGNORE INTO loginreward(userid,minutes,ready) VALUES(@u,0,0)", ("@u", userId));
		MySqlCommand command = new MySqlCommand("SELECT minutes,ready FROM loginreward WHERE userid=@u FOR UPDATE", connection, transaction);
		LoginGauge result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			LoginGauge loginGauge;
			try
			{
				await reader.ReadAsync();
				loginGauge = new LoginGauge(reader.GetInt32(0), reader.GetInt32(1));
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = loginGauge;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static Task SaveLoginGaugeAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, LoginGauge gauge)
	{
		return ExecuteAsync(connection, transaction, "UPDATE loginreward SET minutes=@m,ready=@r WHERE userid=@u", ("@m", gauge.Minutes), ("@r", gauge.Ready), ("@u", userId));
	}

	public async Task<LotteryPurchaseResult> PurchaseLotteryTicketAsync(LotteryPurchaseCommand request)
	{
		if (request.UserId <= 0 || string.IsNullOrEmpty(request.AccountId) || !LotteryRules.IsPaymentType(request.PaymentType) || LotteryRules.HasRepeatedNumber(request.Numbers.ToArray()))
		{
			return new LotteryPurchaseResult(LotteryPurchaseStatus.Rejected, 0, 0, 0);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			LotteryPurchaseResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				LotteryPurchaseResult lotteryPurchaseResult;
				try
				{
					lotteryPurchaseResult = await CommitLotteryPurchaseAsync(connection, transaction, request);
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = lotteryPurchaseResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("lottery", "error al comprar bilhete user={0}: {1}", request.UserId, ex.Message);
			return new LotteryPurchaseResult(LotteryPurchaseStatus.Rejected, 0, 0, 0);
		}
	}

	private static async Task<LotteryPurchaseResult> CommitLotteryPurchaseAsync(MySqlConnection connection, MySqlTransaction transaction, LotteryPurchaseCommand request)
	{
		bool payGold = request.PaymentType == 0;
		int gold = await LockWalletAsync(connection, transaction, request.UserId, request.AccountId, gold: true);
		int cash = await LockWalletAsync(connection, transaction, request.UserId, request.AccountId, gold: false);
		if (gold < 0 || cash < 0)
		{
			throw new InvalidOperationException("Saldo de la cuenta no encontrada.");
		}
		int cost = LotteryRules.Cost(request.PaymentType);
		if ((payGold ? gold : cash) < cost)
		{
			return new LotteryPurchaseResult(LotteryPurchaseStatus.InsufficientFunds, 0, gold, cash);
		}
		int round = await ReadNextLotteryRoundAsync(connection, transaction);
		await InsertLotteryTicketAsync(connection, transaction, request, round);
		if (payGold)
		{
			gold -= cost;
		}
		else
		{
			cash -= cost;
		}
		await UpdateWalletAsync(connection, transaction, request.UserId, request.AccountId, payGold, payGold ? gold : cash);
		await transaction.CommitAsync();
		Log.Ok("lottery", "bilhete comprado user={0}, rodada={1}, pagamento={2}", request.UserId, round, payGold ? "gold" : "cash");
		return new LotteryPurchaseResult(LotteryPurchaseStatus.Success, round, gold, cash);
	}

	private static async Task<int> ReadNextLotteryRoundAsync(MySqlConnection connection, MySqlTransaction transaction)
	{
		MySqlCommand command = new MySqlCommand("SELECT COALESCE(MAX(no),0)+1 FROM loglottery", connection, transaction);
		int result;
		try
		{
			result = Convert.ToInt32(await command.ExecuteScalarAsync());
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task InsertLotteryTicketAsync(MySqlConnection connection, MySqlTransaction transaction, LotteryPurchaseCommand request, int round)
	{
		LotteryNumbers numbers = request.Numbers;
		MySqlCommand command = new MySqlCommand("INSERT INTO lotto (userid,no,buytime,no1,no2,no3,no4,no5,gold,cash) VALUES (@u,@round,NOW(),@n1,@n2,@n3,@n4,@n5,@gold,@cash)", connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@u", request.UserId);
			command.Parameters.AddWithValue("@round", round);
			command.Parameters.AddWithValue("@n1", numbers.No1);
			command.Parameters.AddWithValue("@n2", numbers.No2);
			command.Parameters.AddWithValue("@n3", numbers.No3);
			command.Parameters.AddWithValue("@n4", numbers.No4);
			command.Parameters.AddWithValue("@n5", numbers.No5);
			command.Parameters.AddWithValue("@gold", 1000);
			command.Parameters.AddWithValue("@cash", (request.PaymentType == 1) ? 100 : 0);
			if (await command.ExecuteNonQueryAsync() != 1)
			{
				throw new InvalidOperationException("Boleto no fue guardado.");
			}
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	public async Task<LotteryPageResult> LoadLotteryTicketsAsync(int userId, byte page)
	{
		if (userId <= 0)
		{
			return new LotteryPageResult(LotteryPageStatus.Failed, Array.Empty<LotteryTicket>());
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			LotteryPageResult result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT no,no1,no2,no3,no4,no5 FROM lotto WHERE userid=@u ORDER BY id DESC LIMIT @offset,@count", connection);
				LotteryPageResult lotteryPageResult2;
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					command.Parameters.AddWithValue("@offset", page * 10);
					command.Parameters.AddWithValue("@count", 10);
					List<LotteryTicket> tickets = new List<LotteryTicket>(10);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					LotteryPageResult lotteryPageResult;
					try
					{
						while (await reader.ReadAsync())
						{
							tickets.Add(new LotteryTicket(reader.GetInt32(0), new LotteryNumbers(reader.GetByte(1), reader.GetByte(2), reader.GetByte(3), reader.GetByte(4), reader.GetByte(5))));
						}
						lotteryPageResult = new LotteryPageResult((tickets.Count == 0) ? LotteryPageStatus.Empty : LotteryPageStatus.Success, tickets);
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
					lotteryPageResult2 = lotteryPageResult;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = lotteryPageResult2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("lottery", "error al consultar bilhetes user={0}, página={1}: {2}", userId, page, ex.Message);
			return new LotteryPageResult(LotteryPageStatus.Failed, Array.Empty<LotteryTicket>());
		}
	}

	private static Task EnsureLuckyKeySchemaAsync(MySqlConnection connection)
	{
		return Exec(connection, "ALTER TABLE usergameinfo ADD COLUMN IF NOT EXISTS luckykey INT NOT NULL DEFAULT 0");
	}

	public async Task<uint> LoadLuckyKeysAsync(int userId)
	{
		_ = 3;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			uint result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT luckykey FROM usergameinfo WHERE id=@u", connection);
				uint num;
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					num = (uint)Math.Max(0L, Convert.ToInt64((await command.ExecuteScalarAsync()) ?? ((object)0)));
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "LoadLuckyKeysAsync({0}): {1}", userId, ex.Message);
			return 0u;
		}
	}

	public async Task<uint?> ChangeLuckyKeysAsync(int userId, int delta)
	{
		if (userId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			uint? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync();
				uint? num;
				try
				{
					if (await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET luckykey=luckykey+@d WHERE id=@u AND luckykey+@d>=0", ("@d", delta), ("@u", userId)) != 1)
					{
						await transaction.RollbackAsync();
						num = null;
					}
					else
					{
						MySqlCommand total = new MySqlCommand("SELECT luckykey FROM usergameinfo WHERE id=@u", connection, transaction);
						uint? num2;
						try
						{
							total.Parameters.AddWithValue("@u", userId);
							uint keys = checked((uint)Convert.ToInt64(await total.ExecuteScalarAsync()));
							await transaction.CommitAsync();
							Log.Ok("shop", "Lucky Key: user={0} {1:+0;-0} -> {2}", userId, delta, keys);
							num2 = keys;
						}
						finally
						{
							if (total != null)
							{
								await total.DisposeAsync();
							}
						}
						num = num2;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = num;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "ChangeLuckyKeysAsync(user={0}, {1}): {2}", userId, delta, ex.Message);
			return null;
		}
	}

	private static Task EnsureMatchSettlementSchemaAsync(MySqlConnection connection)
	{
		return Exec(connection, "CREATE TABLE IF NOT EXISTS match_settlement_ledger (match_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,character_id INT NOT NULL,win TINYINT UNSIGNED NOT NULL,lose TINYINT UNSIGNED NOT NULL,draw TINYINT UNSIGNED NOT NULL,created_at DATETIME(6) NOT NULL,PRIMARY KEY(match_id,character_id)) ENGINE=InnoDB");
	}

	public async Task EnsureMatchSettlementSchemaAsync()
	{
		MySqlConnection connection = new MySqlConnection(_conn);
		try
		{
			await connection.OpenAsync();
			await EnsureMatchSettlementSchemaAsync(connection);
		}
		finally
		{
			if (connection != null)
			{
				await connection.DisposeAsync();
			}
		}
	}

	public async Task<bool> SettleMatchAsync(Guid matchId, IReadOnlyCollection<MatchSettlementEntry> entries)
	{
		if (matchId == Guid.Empty || entries.Count == 0)
		{
			return false;
		}
		if (entries.Select((MatchSettlementEntry entry) => entry.CharacterId).Distinct().Count() != entries.Count)
		{
			throw new ArgumentException("Personaje duplicado en el settlement.", "entries");
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync();
				bool flag;
				try
				{
					foreach (MatchSettlementEntry entry in entries)
					{
						await ApplySettlementEntryAsync(connection, transaction, matchId, entry);
					}
					await transaction.CommitAsync();
					flag = true;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "SettleMatchAsync({0}): {1}", matchId, ex.Message);
			return false;
		}
	}

	private static async Task ApplySettlementEntryAsync(MySqlConnection connection, MySqlTransaction transaction, Guid matchId, MatchSettlementEntry entry)
	{
		string key = matchId.ToString("N");
		MySqlCommand insert = new MySqlCommand("INSERT IGNORE INTO match_settlement_ledger (match_id,character_id,win,lose,draw,created_at) VALUES(@match,@char,@win,@lose,@draw,UTC_TIMESTAMP(6))", connection, transaction);
		try
		{
			AddSettlementParameters(insert, key, entry);
			if (await insert.ExecuteNonQueryAsync() == 0)
			{
				await VerifyExistingSettlementAsync(connection, transaction, key, entry);
				return;
			}
			MySqlCommand update = new MySqlCommand("UPDATE characterinfo SET win=win+@win,lose=lose+@lose,draw=draw+@draw WHERE id=@char", connection, transaction);
			try
			{
				update.Parameters.AddWithValue("@win", entry.Win);
				update.Parameters.AddWithValue("@lose", entry.Lose);
				update.Parameters.AddWithValue("@draw", entry.Draw);
				update.Parameters.AddWithValue("@char", entry.CharacterId);
				if (await update.ExecuteNonQueryAsync() != 1)
				{
					throw new InvalidOperationException($"Personaje {entry.CharacterId} no encontrado.");
				}
			}
			finally
			{
				if (update != null)
				{
					await update.DisposeAsync();
				}
			}
		}
		finally
		{
			if (insert != null)
			{
				await insert.DisposeAsync();
			}
		}
	}

	private static async Task VerifyExistingSettlementAsync(MySqlConnection connection, MySqlTransaction transaction, string key, MatchSettlementEntry expected)
	{
		MySqlCommand command = new MySqlCommand("SELECT win,lose,draw FROM match_settlement_ledger WHERE match_id=@match AND character_id=@char FOR UPDATE", connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@match", key);
			command.Parameters.AddWithValue("@char", expected.CharacterId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			try
			{
				if (!(await reader.ReadAsync()) || reader.GetInt32(0) != expected.Win || reader.GetInt32(1) != expected.Lose || reader.GetInt32(2) != expected.Draw)
				{
					throw new InvalidOperationException("Replay de settlement con contenido diferente.");
				}
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private static void AddSettlementParameters(MySqlCommand command, string key, MatchSettlementEntry entry)
	{
		command.Parameters.AddWithValue("@match", key);
		command.Parameters.AddWithValue("@char", entry.CharacterId);
		command.Parameters.AddWithValue("@win", entry.Win);
		command.Parameters.AddWithValue("@lose", entry.Lose);
		command.Parameters.AddWithValue("@draw", entry.Draw);
	}

	public async Task<bool> PostPackageAsync(int userId, StorageItem package, IReadOnlyList<int> prizes)
	{
		if (userId <= 0 || package.Id <= 0 || prizes.Count == 0)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool flag;
				try
				{
					if (!(await AllLiveAsync(connection, transaction, userId, package)))
					{
						await transaction.RollbackAsync();
						flag = false;
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, package.Id, userId);
						foreach (int prize in prizes)
						{
							await InsertPackagePresentAsync(connection, transaction, userId, prize);
						}
						await transaction.CommitAsync();
						Log.Ok("shop", "paquete {0} al correo: user={1} [{2}]", package.ItemId, userId, string.Join(",", prizes));
						flag = true;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "PostPackageAsync(user={0}, item={1}): {2}", userId, package.ItemId, ex.Message);
			return false;
		}
	}

	private static async Task InsertPackagePresentAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int itemId)
	{
		MySqlCommand insert = new MySqlCommand("INSERT INTO pendingpresents(present_id,user_id,added_time,level,limittime,periodstart,exp,sender_char,note,posted) VALUES(@item,@u,NOW(),@level,@limit,0,0,'','Package Item',1)", connection, transaction);
		try
		{
			insert.Parameters.AddWithValue("@item", itemId);
			insert.Parameters.AddWithValue("@limit", TemporaryGiftRules.LimitTime(itemId, StageLevelFreePolicy.CurrentMinuteMarker(DateTime.Now)));
			insert.Parameters.AddWithValue("@u", userId);
			insert.Parameters.AddWithValue("@level", RecordLevel925.InitialLevel(itemId));
			await insert.ExecuteNonQueryAsync();
			await ExecuteCountAsync(connection, transaction, "INSERT INTO logpresent(pending_id,present_id,sender_id,user_id,present_time) VALUES(@pending,@item,@u,@u,NOW())", ("@pending", insert.LastInsertedId), ("@item", itemId), ("@u", userId));
		}
		finally
		{
			if (insert != null)
			{
				await insert.DisposeAsync();
			}
		}
	}

	public async Task<ParsHammerDecision> RenewWithParsHammerAsync(ParsHammerCommand request)
	{
		if (request.UserId <= 0 || request.Weapon.Id <= 0 || request.Hammer.Id <= 0 || request.Weapon.Id == request.Hammer.Id)
		{
			return new ParsHammerDecision(ParsHammerStatus.Unusable);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ParsHammerDecision result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				ParsHammerDecision parsHammerDecision;
				try
				{
					StoredItem weapon = await LoadStoredItemAsync(connection, transaction, request.UserId, request.Weapon.Id, request.Weapon.ItemId);
					StoredItem hammer = await LoadStoredItemAsync(connection, transaction, request.UserId, request.Hammer.Id, request.Hammer.ItemId);
					MySqlCommand clock = new MySqlCommand("SELECT ((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))", connection, transaction);
					long now;
					try
					{
						now = Convert.ToInt64(await clock.ExecuteScalarAsync());
					}
					finally
					{
						if (clock != null)
						{
							await clock.DisposeAsync();
						}
					}
					ParsHammerDecision decision = ((weapon == null || hammer == null || InventoryTimeRules.IsExpired(hammer.LimitTime, now)) ? new ParsHammerDecision(ParsHammerStatus.Unusable) : ParsHammerRules.Evaluate(request.Renewable, weapon.LimitTime, request.HammerPeriodMinutes, now));
					if (decision.Status != 0)
					{
						await transaction.RollbackAsync();
						parsHammerDecision = decision;
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, hammer.Id, request.UserId);
						if (await ExecuteCountAsync(connection, transaction, "UPDATE useriteminfo SET limittime=@limit, periodstart=IF(periodstart>0,periodstart,@now) WHERE id=@row AND userid=@u AND characterid=0", ("@limit", decision.NewLimitTime), ("@now", now), ("@row", weapon.Id), ("@u", request.UserId)) != 1)
						{
							throw new InvalidOperationException("Objeto cambió durante la transacción.");
						}
						clock = new MySqlCommand("SELECT periodstart FROM useriteminfo WHERE id=@row", connection, transaction);
						try
						{
							clock.Parameters.AddWithValue("@row", weapon.Id);
							decision = decision with
							{
								PeriodStart = Convert.ToInt32(await clock.ExecuteScalarAsync())
							};
						}
						finally
						{
							if (clock != null)
							{
								await clock.DisposeAsync();
							}
						}
						await transaction.CommitAsync();
						Log.Ok("shop", "Par's hammer: user={0} fila={1} item={2} vence {3} -> {4} (martillo fila {5})", request.UserId, weapon.Id, request.Weapon.ItemId, weapon.LimitTime, decision.NewLimitTime, hammer.Id);
						parsHammerDecision = decision;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = parsHammerDecision;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "RenewWithParsHammerAsync(user={0}, fila={1}): {2}", request.UserId, request.Weapon.Id, ex.Message);
			return new ParsHammerDecision(ParsHammerStatus.DbError);
		}
	}

	private static async Task EnsurePostStampSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "ALTER TABLE pendingpresents ADD COLUMN IF NOT EXISTS level TINYINT NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS limittime INT NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS periodstart INT NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS exp BIGINT NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS sender_char VARCHAR(16) NOT NULL DEFAULT '',ADD COLUMN IF NOT EXISTS note VARCHAR(100) NOT NULL DEFAULT '',ADD COLUMN IF NOT EXISTS posted TINYINT NOT NULL DEFAULT 0");
		await Exec(connection, "ALTER TABLE useriteminfo ADD COLUMN IF NOT EXISTS postmark TINYINT NOT NULL DEFAULT 0");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS logpoststamp (id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,sender_user INT NOT NULL,sender_char INT NOT NULL,recipient_user INT NOT NULL,recipient_name VARCHAR(16) NOT NULL,item_id INT NOT NULL,stamp_id INT NOT NULL,pending_id INT NOT NULL,sent_time DATETIME NOT NULL,INDEX ix_logpoststamp_sender_day (sender_char,sent_time)) ENGINE=InnoDB");
	}

	public async Task<ushort> CountPostStampsTodayAsync(int characterId)
	{
		_ = 2;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ushort result;
			try
			{
				await connection.OpenAsync();
				result = await CountPostStampsTodayAsync(connection, null, characterId);
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("present", "CountPostStampsTodayAsync({0}): {1}", characterId, ex.Message);
			return 0;
		}
	}

	private static async Task<ushort> CountPostStampsTodayAsync(MySqlConnection connection, MySqlTransaction? transaction, int characterId)
	{
		MySqlCommand command = new MySqlCommand("SELECT COUNT(*) FROM logpoststamp WHERE sender_char=@c AND sent_time>=CURDATE()", connection, transaction);
		ushort result;
		try
		{
			command.Parameters.AddWithValue("@c", characterId);
			result = (ushort)Math.Min(65535L, Convert.ToInt64(await command.ExecuteScalarAsync()));
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	public async Task<PostStampResult> SendPostAsync(PostStampCommand request)
	{
		_ = 16;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			PostStampResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				PostStampResult postStampResult;
				try
				{
					ushort used = await CountPostStampsTodayAsync(connection, transaction, request.SenderCharacterId);
					(int UserId, string Name)? recipient = await FindRecipientAsync(connection, transaction, request.Recipient, request.SenderCharacterId);
					StoredItem stamp = await LoadStoredItemAsync(connection, transaction, request.SenderUserId, request.Stamp.Id, request.Stamp.ItemId);
					PostedItem? item = await LoadPostedItemAsync(connection, transaction, request);
					MySqlCommand clock = new MySqlCommand("SELECT ((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))", connection, transaction);
					long now;
					try
					{
						now = Convert.ToInt64(await clock.ExecuteScalarAsync());
					}
					finally
					{
						if (clock != null)
						{
							await clock.DisposeAsync();
						}
					}
					PostStampStatus status = ((stamp == null || !item.HasValue || InventoryTimeRules.IsExpired(stamp.LimitTime, now)) ? PostStampStatus.Failed : PostStampRules.Evaluate(new PostStampCheck(request.Stamp.ItemId, request.SenderLevel, request.ItemPostType, item.Value.Posted || InventoryTimeRules.IsExpired(item.Value.LimitTime, now), recipient.HasValue, used)));
					if (status != 0)
					{
						await transaction.RollbackAsync();
						postStampResult = new PostStampResult(status, used);
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, stamp.Id, request.SenderUserId);
						await DeleteInventoryItemAsync(connection, transaction, request.Item.Id, request.SenderUserId);
						long pendingId = await InsertPostedPresentAsync(connection, transaction, request, item.Value, recipient.Value.UserId);
						await ExecuteCountAsync(connection, transaction, "INSERT INTO logpoststamp(sender_user,sender_char,recipient_user,recipient_name,item_id,stamp_id,pending_id,sent_time) VALUES(@su,@sc,@ru,@rn,@item,@stamp,@pending,NOW())", ("@su", request.SenderUserId), ("@sc", request.SenderCharacterId), ("@ru", recipient.Value.UserId), ("@rn", recipient.Value.Name), ("@item", request.Item.ItemId), ("@stamp", request.Stamp.ItemId), ("@pending", pendingId));
						await ExecuteCountAsync(connection, transaction, "INSERT INTO logpresent(pending_id,present_id,sender_id,user_id,present_time) VALUES(@pending,@item,@su,@ru,NOW())", ("@pending", pendingId), ("@item", request.Item.ItemId), ("@su", request.SenderUserId), ("@ru", recipient.Value.UserId));
						await transaction.CommitAsync();
						Log.Ok("present", "correo: char {0} envió {1} (fila {2}) a '{3}' con sello {4}; pending={5}", request.SenderCharacterId, request.Item.ItemId, request.Item.Id, recipient.Value.Name, request.Stamp.ItemId, pendingId);
						postStampResult = new PostStampResult(PostStampStatus.Sent, (ushort)(used + 1));
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = postStampResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("present", "SendPostAsync(char={0}): {1}", request.SenderCharacterId, ex.Message);
			return new PostStampResult(PostStampStatus.Failed, 0);
		}
	}

	private static async Task<PostedItem?> LoadPostedItemAsync(MySqlConnection connection, MySqlTransaction transaction, PostStampCommand request)
	{
		MySqlCommand command = new MySqlCommand("SELECT level,limittime,periodstart,exp,postmark<>0 OR EXISTS(SELECT 1 FROM useritemsocket s WHERE s.row_id=useriteminfo.id AND (s.s0|s.s1|s.s2|s.s3|s.s4|s.s5)<>0) OR EXISTS(SELECT 1 FROM useritemgrade g WHERE g.row_id=useriteminfo.id),appearance FROM useriteminfo WHERE id=@row AND userid=@u AND characterid=0 AND itemid=@item FOR UPDATE", connection, transaction);
		PostedItem? result;
		try
		{
			command.Parameters.AddWithValue("@row", request.Item.Id);
			command.Parameters.AddWithValue("@u", request.SenderUserId);
			command.Parameters.AddWithValue("@item", request.Item.ItemId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			PostedItem? postedItem;
			try
			{
				postedItem = ((await reader.ReadAsync()) ? new PostedItem?(new PostedItem(reader.GetInt32(0), reader.GetInt32(1), reader.GetInt32(2), reader.GetInt64(3), reader.GetInt64(4) != 0, reader.GetInt32(5))) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = postedItem;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<(int UserId, string Name)?> FindRecipientAsync(MySqlConnection connection, MySqlTransaction transaction, string name, int senderCharacterId)
	{
		MySqlCommand command = new MySqlCommand("SELECT userid,name FROM characterinfo WHERE name=@n AND id<>@sender AND auth<>10 LIMIT 1", connection, transaction);
		(int UserId, string Name)? result;
		try
		{
			command.Parameters.AddWithValue("@n", name);
			command.Parameters.AddWithValue("@sender", senderCharacterId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			(int UserId, string Name)? tuple;
			try
			{
				tuple = ((await reader.ReadAsync()) ? new(int, string)?((reader.GetInt32(0), reader.GetString(1))) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = tuple;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<long> InsertPostedPresentAsync(MySqlConnection connection, MySqlTransaction transaction, PostStampCommand request, PostedItem item, int recipientUserId)
	{
		MySqlCommand insert = new MySqlCommand("INSERT INTO pendingpresents(present_id,user_id,added_time,level,limittime,periodstart,exp,sender_char,note,posted,appearance) VALUES(@item,@u,NOW(),@level,@limit,@start,@exp,@sender,@note,1,@appearance)", connection, transaction);
		long lastInsertedId;
		try
		{
			insert.Parameters.AddWithValue("@item", request.Item.ItemId);
			insert.Parameters.AddWithValue("@u", recipientUserId);
			insert.Parameters.AddWithValue("@level", item.Level);
			insert.Parameters.AddWithValue("@limit", item.LimitTime);
			insert.Parameters.AddWithValue("@start", item.PeriodStart);
			insert.Parameters.AddWithValue("@exp", item.Exp);
			insert.Parameters.AddWithValue("@sender", request.SenderName);
			insert.Parameters.AddWithValue("@note", request.Note);
			insert.Parameters.AddWithValue("@appearance", item.Appearance);
			await insert.ExecuteNonQueryAsync();
			lastInsertedId = insert.LastInsertedId;
		}
		finally
		{
			if (insert != null)
			{
				await insert.DisposeAsync();
			}
		}
		return lastInsertedId;
	}

	private static async Task EnsurePowerPackSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "CREATE TABLE IF NOT EXISTS power_pack (userid INT NOT NULL PRIMARY KEY, ends DATETIME NOT NULL, last_day INT NOT NULL DEFAULT 0)");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS logbuypowerpack (id INT NOT NULL AUTO_INCREMENT PRIMARY KEY, userid INT NOT NULL, extend TINYINT NOT NULL, buycash INT NOT NULL, ends_prev DATETIME NULL, ends_cur DATETIME NOT NULL, buytime DATETIME NOT NULL)");
	}

	public async Task<PowerPackState?> LoadPowerPackAsync(int userId)
	{
		if (userId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			PowerPackState result;
			try
			{
				await connection.OpenAsync();
				result = await ReadPowerPackAsync(connection, null, userId, forUpdate: false);
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "LoadPowerPackAsync(user={0}): {1}", userId, ex.Message);
			return null;
		}
	}

	private static async Task<PowerPackState?> ReadPowerPackAsync(MySqlConnection connection, MySqlTransaction? transaction, int userId, bool forUpdate)
	{
		MySqlCommand command = new MySqlCommand("SELECT ends,last_day FROM power_pack WHERE userid=@u" + (forUpdate ? " FOR UPDATE" : ""), connection, transaction);
		PowerPackState result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			PowerPackState powerPackState;
			try
			{
				powerPackState = ((await reader.ReadAsync()) ? new PowerPackState(reader.GetDateTime(0), reader.GetInt32(1)) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = powerPackState;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	public async Task<PowerPackPurchaseResult> PurchasePowerPackAsync(int userId, string account, DateTime now)
	{
		if (userId <= 0 || string.IsNullOrEmpty(account))
		{
			return new PowerPackPurchaseResult(4);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			PowerPackPurchaseResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				PowerPackPurchaseResult powerPackPurchaseResult;
				try
				{
					int cash = await LockPowerUserCashAsync(connection, transaction, account);
					if (cash < 0)
					{
						powerPackPurchaseResult = new PowerPackPurchaseResult(4);
					}
					else
					{
						PowerPackState previous = await ReadPowerPackAsync(connection, transaction, userId, forUpdate: true);
						bool extended = PowerPackRules.IsActive(previous?.Ends, now);
						DateTime ends = PowerPackRules.NextEnd(previous?.Ends, now);
						if (PowerPackRules.ExceedsAdvance(ends, now))
						{
							powerPackPurchaseResult = new PowerPackPurchaseResult(3, previous.Ends, cash, extended);
						}
						else if (cash < 4000)
						{
							powerPackPurchaseResult = new PowerPackPurchaseResult(2, default(DateTime), cash);
						}
						else
						{
							int nextCash = cash - 4000;
							await ExecuteAsync(connection, transaction, SpendableCashUpdateSql("@cash"), ("@cash", nextCash), ("@account", account));
							await ExecuteAsync(connection, transaction, "INSERT INTO power_pack(userid,ends,last_day) VALUES(@u,@e,0) ON DUPLICATE KEY UPDATE ends=@e", ("@u", userId), ("@e", ends));
							await RenewPowerPackNecklaceAsync(connection, transaction, userId, ends);
							(string, object)[] obj = new(string, object)[5]
							{
								("@u", userId),
								("@extend", extended ? 1 : 0),
								("@cash", 4000),
								default((string, object)),
								default((string, object))
							};
							DateTime? dateTime = previous?.Ends;
							object item;
							if (dateTime.HasValue)
							{
								DateTime valueOrDefault = dateTime.GetValueOrDefault();
								item = valueOrDefault;
							}
							else
							{
								item = DBNull.Value;
							}
							obj[3] = ("@prev", item);
							obj[4] = ("@cur", ends);
							await ExecuteAsync(connection, transaction, "INSERT INTO logbuypowerpack(userid,extend,buycash,ends_prev,ends_cur,buytime) VALUES(@u,@extend,@cash,@prev,@cur,NOW())", obj);
							await transaction.CommitAsync();
							powerPackPurchaseResult = new PowerPackPurchaseResult(0, ends, nextCash, extended);
						}
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = powerPackPurchaseResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "PurchasePowerPackAsync(user={0}): {1}", userId, ex.Message);
			return new PowerPackPurchaseResult(4);
		}
	}

	private static async Task RenewPowerPackNecklaceAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, DateTime ends)
	{
		long marker = StageLevelFreePolicy.CurrentMinuteMarker(ends);
		if (await ExecuteCountAsync(connection, transaction, "UPDATE useriteminfo SET limittime=@m WHERE userid=@u AND itemid=@item AND limittime>0", ("@m", marker), ("@u", userId), ("@item", 19039)) + await ExecuteCountAsync(connection, transaction, "UPDATE pendingpresents SET limittime=@m WHERE user_id=@u AND present_id=@item AND limittime>0", ("@m", marker), ("@u", userId), ("@item", 19039)) == 0)
		{
			await InsertPowerPackGiftAsync(connection, transaction, userId, 19039, marker, "PowerPack Necklace");
		}
	}

	private static async Task InsertPowerPackGiftAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int itemId, long limitTime, string note)
	{
		MySqlCommand insert = new MySqlCommand("INSERT INTO pendingpresents(present_id,user_id,added_time,level,limittime,periodstart,exp,sender_char,note,posted) VALUES(@item,@u,NOW(),@level,@limit,0,0,'',@note,1)", connection, transaction);
		try
		{
			insert.Parameters.AddWithValue("@item", itemId);
			insert.Parameters.AddWithValue("@u", userId);
			insert.Parameters.AddWithValue("@level", RecordLevel925.InitialLevel(itemId));
			insert.Parameters.AddWithValue("@limit", limitTime);
			insert.Parameters.AddWithValue("@note", note);
			await insert.ExecuteNonQueryAsync();
			await ExecuteCountAsync(connection, transaction, "INSERT INTO logpresent(pending_id,present_id,sender_id,user_id,present_time) VALUES(@pending,@item,@u,@u,NOW())", ("@pending", insert.LastInsertedId), ("@item", itemId), ("@u", userId));
		}
		finally
		{
			if (insert != null)
			{
				await insert.DisposeAsync();
			}
		}
	}

	public async Task<bool?> DeliverPowerPackDailyAsync(int userId, int today, DateTime now)
	{
		if (userId <= 0)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool? flag;
				try
				{
					PowerPackState powerPackState = await ReadPowerPackAsync(connection, transaction, userId, forUpdate: true);
					if (powerPackState == null || !PowerPackRules.GiftDue(powerPackState.Ends, powerPackState.LastDay, today, now))
					{
						await transaction.RollbackAsync();
						flag = false;
					}
					else
					{
						foreach (int dailyGift in PowerPackRules.DailyGifts)
						{
							await InsertPowerPackGiftAsync(connection, transaction, userId, dailyGift, 0L, "PowerPack Item");
						}
						await ExecuteAsync(connection, transaction, "UPDATE power_pack SET last_day=@d WHERE userid=@u", ("@d", today), ("@u", userId));
						await transaction.CommitAsync();
						flag = true;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "DeliverPowerPackDailyAsync(user={0}): {1}", userId, ex.Message);
			return null;
		}
	}

	public async Task<DateTime?> LoadPowerUserExpirationAsync(int userId)
	{
		MySqlConnection connection = new MySqlConnection(_conn);
		DateTime? result;
		try
		{
			await connection.OpenAsync();
			MySqlCommand command = new MySqlCommand("SELECT NULLIF(powertimedate,'0000-00-00 00:00:00') FROM usergameinfo WHERE id=@u", connection);
			DateTime? dateTime;
			try
			{
				command.Parameters.AddWithValue("@u", userId);
				object obj = await command.ExecuteScalarAsync();
				dateTime = ((obj == null || obj is DBNull) ? null : new DateTime?(Convert.ToDateTime(obj)));
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
			result = dateTime;
		}
		finally
		{
			if (connection != null)
			{
				await connection.DisposeAsync();
			}
		}
		return result;
	}

	public async Task<PowerUserPurchaseResult> PurchasePowerUserAsync(PowerUserPurchaseCommand request)
	{
		if (request.UserId <= 0 || string.IsNullOrEmpty(request.AccountId) || request.Mode > 1 || request.BasePrice <= 0 || request.BonusPoints < 0 || request.DurationDays <= 0)
		{
			return new PowerUserPurchaseResult(PowerUserPurchaseStatus.Failed);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			PowerUserPurchaseResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				PowerUserPurchaseResult powerUserPurchaseResult;
				try
				{
					PaymentResolution paymentResolution = await ResolvePaymentAsync(connection, transaction, new PaymentQuoteRequest(request.UserId, request.Payment, request.BasePrice, PayCash: true, FreePowerUserCard: true));
					powerUserPurchaseResult = ((paymentResolution.FailureStatus == 0) ? (await CommitPowerUserPurchaseAsync(connection, transaction, request, paymentResolution)) : new PowerUserPurchaseResult((PowerUserPurchaseStatus)paymentResolution.FailureStatus));
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = powerUserPurchaseResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "Power User transacional user={0}: {1}", request.UserId, ex.Message);
			return new PowerUserPurchaseResult(PowerUserPurchaseStatus.Failed);
		}
	}

	private static async Task<PowerUserPurchaseResult> CommitPowerUserPurchaseAsync(MySqlConnection connection, MySqlTransaction transaction, PowerUserPurchaseCommand request, PaymentResolution payment)
	{
		int cash = await LockPowerUserCashAsync(connection, transaction, request.AccountId);
		if (cash < payment.Cost)
		{
			return new PowerUserPurchaseResult(PowerUserPurchaseStatus.InsufficientCash, 0, cash);
		}
		PowerUserState previous = await LockPowerUserStateAsync(connection, transaction, request.UserId);
		if (previous == null)
		{
			return new PowerUserPurchaseResult(PowerUserPurchaseStatus.Failed, 0, cash);
		}
		long? couponLogId = await ConsumeCouponAsync(connection, transaction, request.UserId, payment, CharacterEconomyRules.PowerUserProduct(request.Mode));
		int nextCash = cash - payment.Cost;
		int nextPoints = checked(previous.Points + request.BonusPoints);
		uint powerTimeMarker = await UpdatePowerUserAsync(connection, transaction, request, nextCash, nextPoints);
		DateTime expiresAt = await ReadPowerUserExpirationAsync(connection, transaction, request.UserId);
		PowerUserLogEntry entry = new PowerUserLogEntry(request.UserId, request.Mode, payment.Cost, previous.PowerTime, powerTimeMarker, previous.Points, nextPoints, expiresAt, couponLogId);
		await InsertPowerUserLogAsync(connection, transaction, entry);
		await transaction.CommitAsync();
		return new PowerUserPurchaseResult(PowerUserPurchaseStatus.Success, previous.Gold, nextCash, powerTimeMarker, nextPoints, expiresAt, payment.CouponRowId, payment.CouponItemId);
	}

	private static async Task<int> LockPowerUserCashAsync(MySqlConnection connection, MySqlTransaction transaction, string accountId)
	{
		MySqlCommand command = new MySqlCommand("SELECT cash+rcash FROM cash WHERE id=@id FOR UPDATE", connection, transaction);
		int result;
		try
		{
			command.Parameters.AddWithValue("@id", accountId);
			object obj = await command.ExecuteScalarAsync();
			result = ((obj == null) ? (-1) : Convert.ToInt32(obj));
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<PowerUserState?> LockPowerUserStateAsync(MySqlConnection connection, MySqlTransaction transaction, int userId)
	{
		MySqlCommand command = new MySqlCommand("SELECT gold,powerlevelpoint,powertime FROM usergameinfo WHERE id=@u FOR UPDATE", connection, transaction);
		PowerUserState result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			PowerUserState powerUserState;
			try
			{
				powerUserState = ((await reader.ReadAsync()) ? new PowerUserState(reader.GetInt32(0), reader.GetInt32(1), reader.GetInt64(2)) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = powerUserState;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<uint> UpdatePowerUserAsync(MySqlConnection connection, MySqlTransaction transaction, PowerUserPurchaseCommand request, int cash, int points)
	{
		await ExecuteAsync(connection, transaction, SpendableCashUpdateSql("@cash"), ("@cash", cash), ("@account", request.AccountId));
		string text = "powertime=LEAST(GREATEST(powertime,((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())))+@minutes,((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))+@maxMinutes),powertimedate=LEAST(DATE_ADD(IF(powertimedate>NOW(),powertimedate,NOW()),INTERVAL @days DAY),DATE_ADD(NOW(),INTERVAL @maxDays DAY))";
		await ExecuteAsync(connection, transaction, "UPDATE usergameinfo SET powerlevelpoint=@points," + text + " WHERE id=@u", ("@points", points), ("@minutes", request.DurationDays * 1440), ("@days", request.DurationDays), ("@maxMinutes", 1576800), ("@maxDays", 1095), ("@u", request.UserId));
		MySqlCommand marker = new MySqlCommand("SELECT powertime FROM usergameinfo WHERE id=@u", connection, transaction);
		uint result;
		try
		{
			marker.Parameters.AddWithValue("@u", request.UserId);
			result = Convert.ToUInt32(await marker.ExecuteScalarAsync());
		}
		finally
		{
			if (marker != null)
			{
				await marker.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<DateTime> ReadPowerUserExpirationAsync(MySqlConnection connection, MySqlTransaction transaction, int userId)
	{
		MySqlCommand command = new MySqlCommand("SELECT powertimedate FROM usergameinfo WHERE id=@u", connection, transaction);
		DateTime result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			object obj = await command.ExecuteScalarAsync();
			if (obj == null || obj is DBNull)
			{
				throw new InvalidOperationException("Vigencia del Power User no fue guardada.");
			}
			result = Convert.ToDateTime(obj);
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static Task InsertPowerUserLogAsync(MySqlConnection connection, MySqlTransaction transaction, PowerUserLogEntry entry)
	{
		return ExecuteAsync(connection, transaction, "INSERT INTO logbuypoweruser(userid,extend,buycash,powertime_prev,powertime_cur,buytime,powertime,powerlevelpoint_prev,powerlevelpoint_cur,coupon_log_id) VALUES(@u,@extend,@cash,@timePrev,@timeCur,NOW(),@expires,@pointsPrev,@pointsCur,@coupon)", ("@u", entry.UserId), ("@extend", entry.Mode), ("@cash", entry.Cost), ("@timePrev", entry.PreviousMarker), ("@timeCur", entry.CurrentMarker), ("@expires", entry.ExpiresAt), ("@pointsPrev", entry.PreviousPoints), ("@pointsCur", entry.CurrentPoints), ("@coupon", entry.CouponLogId?.ToString() ?? ""));
	}

	public async Task<StatAllocationResult> AllocateStatTransactionalAsync(int userId, int characterId, byte statIndex, int amount = 1)
	{
		string[] columns = AllocatableStatColumns;
		if (userId <= 0 || characterId <= 0 || statIndex >= columns.Length)
		{
			return new StatAllocationResult(5, 0, 0, 0, 0);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			StatAllocationResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				StatAllocationResult statAllocationResult;
				try
				{
					statAllocationResult = await CommitStatAllocationAsync(connection, transaction, userId, characterId, columns[statIndex], amount);
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = statAllocationResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "asignación transacional user={0} char={1}: {2}", userId, characterId, ex.Message);
			return new StatAllocationResult(1, 0, 0, 0, 0);
		}
	}

	private static async Task<StatAllocationResult> CommitStatAllocationAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int characterId, string column, int amount)
	{
		(int Stat, int LevelPoints, bool Extended, int BuffPoints)? character = await LockAllocationCharacterAsync(connection, transaction, userId, characterId, column);
		if (!character.HasValue)
		{
			return new StatAllocationResult(1, 0, 0, 0, 0);
		}
		int powerPoints = await LockAllocationPowerPointsAsync(connection, transaction, userId);
		if (powerPoints < 0)
		{
			return new StatAllocationResult(1, 0, 0, 0, 0);
		}
		if (character.Value.Stat >= CharacterStatRules.AllocationLimit(character.Value.Extended))
		{
			return new StatAllocationResult(4, 0, 0, 0, 0);
		}
		if (character.Value.LevelPoints <= 0 && powerPoints <= 0 && character.Value.BuffPoints <= 0)
		{
			return new StatAllocationResult(3, 0, 0, 0, 0);
		}
		CharacterStatRules.AllocationPlan plan = CharacterStatRules.PlanAllocation(character.Value.Stat, CharacterStatRules.AllocationLimit(character.Value.Extended), character.Value.LevelPoints, powerPoints, amount, character.Value.BuffPoints);
		int levelPoints = plan.LevelPoints;
		powerPoints = plan.PowerPoints;
		await ExecuteAsync(connection, transaction, $"UPDATE characterinfo SET {column}={column}+@applied,levelpoint=@level," + "statbuff=statbuff-@fromBuff WHERE id=@char", ("@applied", plan.Applied), ("@level", levelPoints), ("@fromBuff", plan.FromBuff), ("@char", characterId));
		await ExecuteAsync(connection, transaction, "UPDATE usergameinfo SET powerlevelpoint=@power WHERE id=@u", ("@power", powerPoints), ("@u", userId));
		if (plan.FromBuff > 0)
		{
			await TrackStatBuffSpentAsync(connection, transaction, characterId, column, plan.FromBuff);
		}
		await transaction.CommitAsync();
		return checked(new StatAllocationResult(0, (ushort)(character.Value.Stat + plan.Applied), (ushort)levelPoints, (ushort)powerPoints, (ushort)plan.BuffPoints));
	}

	private static async Task<(int Stat, int LevelPoints, bool Extended, int BuffPoints)?> LockAllocationCharacterAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int characterId, string column)
	{
		MySqlCommand command = new MySqlCommand($"SELECT {column},levelpoint,statextension>{"((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))"},IF(statbuffexpiry>{"((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))"},statbuff,0) FROM characterinfo " + "WHERE id=@char AND userid=@u FOR UPDATE", connection, transaction);
		(int Stat, int LevelPoints, bool Extended, int BuffPoints)? result;
		try
		{
			command.Parameters.AddWithValue("@char", characterId);
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			(int Stat, int LevelPoints, bool Extended, int BuffPoints)? tuple;
			try
			{
				tuple = ((await reader.ReadAsync()) ? new(int, int, bool, int)?((reader.GetInt32(0), reader.GetInt32(1), Convert.ToInt64(reader.GetValue(2)) != 0, Convert.ToInt32(reader.GetValue(3)))) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = tuple;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<int> LockAllocationPowerPointsAsync(MySqlConnection connection, MySqlTransaction transaction, int userId)
	{
		MySqlCommand command = new MySqlCommand("SELECT powerlevelpoint FROM usergameinfo WHERE id=@u FOR UPDATE", connection, transaction);
		int result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			object obj = await command.ExecuteScalarAsync();
			result = ((obj == null) ? (-1) : Convert.ToInt32(obj));
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	public async Task<int?> CountPendingPresentsAsync(int userId)
	{
		return (userId > 0) ? (await CountPendingPresentsAsync(new int[1] { userId }))?.GetValueOrDefault(userId) : new int?(0);
	}

	public async Task<IReadOnlyDictionary<int, int>?> CountPendingPresentsAsync(IReadOnlyList<int> userIds)
	{
		Dictionary<int, int> counts = new Dictionary<int, int>();
		if (userIds.Count == 0)
		{
			return counts;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			IReadOnlyDictionary<int, int> result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT user_id,COUNT(*) FROM pendingpresents WHERE user_id IN (" + string.Join(",", from i in Enumerable.Range(0, userIds.Count)
					select "@u" + i) + ") GROUP BY user_id", connection);
				IReadOnlyDictionary<int, int> readOnlyDictionary2;
				try
				{
					for (int j = 0; j < userIds.Count; j++)
					{
						command.Parameters.AddWithValue("@u" + j, userIds[j]);
					}
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					IReadOnlyDictionary<int, int> readOnlyDictionary;
					try
					{
						while (await reader.ReadAsync())
						{
							counts[reader.GetInt32(0)] = Convert.ToInt32(reader.GetValue(1));
						}
						readOnlyDictionary = counts;
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
					readOnlyDictionary2 = readOnlyDictionary;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = readOnlyDictionary2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("present", "CountPendingPresentsAsync({0} cuentas): {1}", userIds.Count, ex.Message);
			return null;
		}
	}

	private static async Task EnsurePresentRowStateSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "ALTER TABLE pendingpresents ADD COLUMN IF NOT EXISTS sockets VARBINARY(12) NULL");
		await Exec(connection, "ALTER TABLE pendingpresents ADD COLUMN IF NOT EXISTS grade_data VARBINARY(14) NULL");
	}

	public async Task<PresentPeekResult> PeekPresentAsync(int userId, int? pendingId = null)
	{
		_ = 5;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			PresentPeekResult result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT id,present_id,level,sender_char,note,limittime FROM pendingpresents WHERE user_id=@u AND (@id IS NULL OR id=@id) ORDER BY id LIMIT 1", connection);
				PresentPeekResult presentPeekResult2;
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					command.Parameters.AddWithValue("@id", ((object)pendingId) ?? DBNull.Value);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					PresentPeekResult presentPeekResult;
					try
					{
						if (!(await reader.ReadAsync()))
						{
							presentPeekResult = new PresentPeekResult(PresentPeekStatus.Empty, 0, 0, 0, 0, 0, 0);
						}
						else
						{
							int @int = reader.GetInt32(1);
							presentPeekResult = new PresentPeekResult(PresentPeekStatus.Success, reader.GetInt32(0), @int, 0, RecordLevel925.Wire(@int, reader.GetInt32(2)), 0, 0)
							{
								Sender = reader.GetString(3),
								Note = reader.GetString(4),
								LimitTime = checked((uint)Math.Max(0, reader.GetInt32(5)))
							};
						}
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
					presentPeekResult2 = presentPeekResult;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = presentPeekResult2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("present", "peek user={0}: {1}", userId, ex.Message);
			return new PresentPeekResult(PresentPeekStatus.Empty, 0, 0, 0, 0, 0, 0);
		}
	}

	public async Task<PresentPageRows> LoadPresentPageAsync(int userId, int pageIndex, int pageSize = 10)
	{
		if (pageSize < 1)
		{
			pageSize = 1;
		}
		if (pageIndex < 0)
		{
			pageIndex = 0;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			PresentPageRows result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand count = new MySqlCommand("SELECT COUNT(*) FROM pendingpresents WHERE user_id=@u", connection);
				int total;
				try
				{
					count.Parameters.AddWithValue("@u", userId);
					total = Convert.ToInt32((await count.ExecuteScalarAsync()) ?? ((object)0));
				}
				finally
				{
					if (count != null)
					{
						await count.DisposeAsync();
					}
				}
				List<PresentPageRow> rows = new List<PresentPageRow>();
				int num = Math.Max(1, (total + pageSize - 1) / pageSize);
				int page = Math.Min(pageIndex, num - 1);
				int lastPage = Math.Min(255, num - 1);
				count = new MySqlCommand("SELECT id,present_id,(((TO_DAYS(added_time)*24+HOUR(added_time))*60+MINUTE(added_time))+@keep*1440) FROM pendingpresents WHERE user_id=@u ORDER BY id LIMIT @skip,@take", connection);
				try
				{
					count.Parameters.AddWithValue("@u", userId);
					count.Parameters.AddWithValue("@skip", page * pageSize);
					count.Parameters.AddWithValue("@take", pageSize);
					count.Parameters.AddWithValue("@keep", 30);
					MySqlDataReader reader = await count.ExecuteReaderAsync();
					try
					{
						while (await reader.ReadAsync())
						{
							rows.Add(new PresentPageRow(reader.GetInt32(0), reader.GetInt32(1), checked((uint)Convert.ToInt64(reader.GetValue(2)))));
						}
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
				}
				finally
				{
					if (count != null)
					{
						await count.DisposeAsync();
					}
				}
				result = new PresentPageRows(rows.ToArray(), (byte)page, (byte)lastPage, total);
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("present", "page user={0} page={1}: {2}", userId, pageIndex, ex.Message);
			return new PresentPageRows(Array.Empty<PresentPageRow>(), 0, 0, 0);
		}
	}

	public async Task<PresentAcceptResult> AcceptPresentAsync(int userId, int pendingId, ushort slot, bool slotAvailable, bool firstOnly = true, Func<int, int>? unitsFor = null)
	{
		if (!slotAvailable)
		{
			return new PresentAcceptResult(PresentAcceptStatus.SlotOccupied, 0, 0, 0, 0);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			PresentAcceptResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync();
				PresentAcceptResult presentAcceptResult;
				try
				{
					PendingPresent? first = await LoadPresentForUpdateAsync(connection, transaction, userId, firstOnly ? null : new int?(pendingId));
					PresentAcceptResult presentAcceptResult2;
					if (!first.HasValue)
					{
						presentAcceptResult = new PresentAcceptResult(PresentAcceptStatus.Empty, 0, 0, 0, 0);
					}
					else if (first.Value.PendingId != pendingId)
					{
						presentAcceptResult = new PresentAcceptResult(PresentAcceptStatus.NotFirst, 0, 0, 0, 0);
					}
					else if (!(await ItemExistsAsync(connection, transaction, first.Value.ItemId)))
					{
						presentAcceptResult = new PresentAcceptResult(PresentAcceptStatus.Failed, 0, 0, 0, 0);
					}
					else
					{
						await LockInventoryAsync(connection, transaction, userId);
						if (await IsStorageSlotOccupiedAsync(connection, transaction, userId, slot))
						{
							presentAcceptResult = new PresentAcceptResult(PresentAcceptStatus.SlotOccupied, 0, 0, 0, 0);
						}
						else
						{
							MySqlCommand count = new MySqlCommand("SELECT COUNT(DISTINCT slot) FROM useriteminfo WHERE userid=@u AND characterid=0", connection, transaction);
							try
							{
								count.Parameters.AddWithValue("@u", userId);
								if (Convert.ToInt32(await count.ExecuteScalarAsync()) >= 120)
								{
									presentAcceptResult2 = new PresentAcceptResult(PresentAcceptStatus.SlotOccupied, 0, 0, 0, 0);
									goto IL_05dc;
								}
							}
							finally
							{
								if (count != null)
								{
									await count.DisposeAsync();
								}
							}
							PendingPresent present = first.Value;
							int rowId = await InsertInventoryItemAsync(connection, transaction, userId, present.ItemId, slot, present.Level, present.LimitTime, present.Exp);
							if (present.PeriodStart > 0 || present.Posted || present.Appearance != 0)
							{
								await ExecuteCountAsync(connection, transaction, "UPDATE useriteminfo SET periodstart=@start,postmark=@posted,appearance=@appearance WHERE id=@row", ("@start", present.PeriodStart), ("@posted", present.Posted ? 1 : 0), ("@appearance", present.Appearance), ("@row", rowId));
							}
							ushort[] sockets = ItemRowState.DecodeSockets(present.Sockets);
							if (sockets != null)
							{
								await SaveSocketsAsync(connection, transaction, userId, rowId, sockets);
							}
							(byte, byte, byte[])? tuple = ItemRowState.DecodeGrade(present.Grade);
							object obj;
							if (tuple.HasValue)
							{
								(byte, byte, byte[]) valueOrDefault = tuple.GetValueOrDefault();
								obj = new ItemGrade(valueOrDefault.Item1, valueOrDefault.Item2, valueOrDefault.Item3);
							}
							else
							{
								obj = null;
							}
							ItemGrade grade = (ItemGrade)obj;
							if (grade != null)
							{
								await SaveGradeAsync(connection, transaction, userId, rowId, grade);
							}
							int units = Math.Max(1, unitsFor?.Invoke(present.ItemId) ?? 1);
							for (int i = 1; i < units; i++)
							{
								await InsertInventoryItemAsync(connection, transaction, userId, present.ItemId, slot, present.Level, present.LimitTime, present.Exp);
							}
							await RemovePendingPresentAsync(connection, transaction, pendingId, userId);
							count = new MySqlCommand("UPDATE logpresent SET accept_time=NOW() WHERE pending_id=@id AND user_id=@u", connection, transaction);
							try
							{
								count.Parameters.AddWithValue("@id", pendingId);
								count.Parameters.AddWithValue("@u", userId);
								await count.ExecuteNonQueryAsync();
							}
							finally
							{
								if (count != null)
								{
									await count.DisposeAsync();
								}
							}
							await transaction.CommitAsync();
							presentAcceptResult = new PresentAcceptResult(PresentAcceptStatus.Success, rowId, present.ItemId, slot, checked((byte)Math.Max(present.Level, RecordLevel925.InitialLevel(present.ItemId))))
							{
								LimitTime = present.LimitTime,
								PeriodStart = present.PeriodStart,
								Posted = present.Posted,
								Appearance = present.Appearance,
								Count = units,
								Sockets = sockets,
								Grade = grade
							};
						}
					}
					goto end_IL_01d9;
					IL_05dc:
					presentAcceptResult = presentAcceptResult2;
					end_IL_01d9:;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = presentAcceptResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("present", "accept user={0} pending={1} slot={2}: {3}", userId, pendingId, slot, ex.Message);
			return new PresentAcceptResult(PresentAcceptStatus.Failed, 0, 0, 0, 0);
		}
	}

	public async Task<PresentDisposeResult> DisposePresentAsync(int userId, int pendingId, bool firstOnly = true)
	{
		_ = 8;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			PresentDisposeResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync();
				PresentDisposeResult presentDisposeResult;
				try
				{
					PendingPresent? pendingPresent = await LoadPresentForUpdateAsync(connection, transaction, userId, firstOnly ? null : new int?(pendingId));
					if (!pendingPresent.HasValue)
					{
						presentDisposeResult = new PresentDisposeResult(PresentDisposeStatus.Empty);
					}
					else if (pendingPresent.Value.PendingId != pendingId)
					{
						presentDisposeResult = new PresentDisposeResult(PresentDisposeStatus.NotFirst);
					}
					else
					{
						await RemovePendingPresentAsync(connection, transaction, pendingId, userId);
						MySqlCommand audit = new MySqlCommand("UPDATE logpresent SET dispose_time=NOW() WHERE pending_id=@id AND user_id=@u", connection, transaction);
						try
						{
							audit.Parameters.AddWithValue("@id", pendingId);
							audit.Parameters.AddWithValue("@u", userId);
							await audit.ExecuteNonQueryAsync();
						}
						finally
						{
							if (audit != null)
							{
								await audit.DisposeAsync();
							}
						}
						await transaction.CommitAsync();
						presentDisposeResult = new PresentDisposeResult(PresentDisposeStatus.Success);
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = presentDisposeResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("present", "dispose user={0} pending={1}: {2}", userId, pendingId, ex.Message);
			return new PresentDisposeResult(PresentDisposeStatus.Failed);
		}
	}

	private static async Task<PendingPresent?> LoadPresentForUpdateAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int? pendingId)
	{
		MySqlCommand command = new MySqlCommand("SELECT id,present_id,level,limittime,periodstart,exp,posted,appearance,sockets,grade_data FROM pendingpresents WHERE user_id=@u AND (@id IS NULL OR id=@id) ORDER BY id LIMIT 1 FOR UPDATE", connection, transaction);
		PendingPresent? result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			command.Parameters.AddWithValue("@id", ((object)pendingId) ?? DBNull.Value);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			PendingPresent? pendingPresent;
			try
			{
				pendingPresent = ((await reader.ReadAsync()) ? new PendingPresent?(new PendingPresent(reader.GetInt32(0), reader.GetInt32(1), reader.GetInt32(2), reader.GetInt32(3), reader.GetInt32(4), reader.GetInt64(5), reader.GetInt32(6) != 0, reader.GetInt32(7), reader.IsDBNull(8) ? null : ((byte[])reader.GetValue(8)), reader.IsDBNull(9) ? null : ((byte[])reader.GetValue(9)))) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = pendingPresent;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<bool> ItemExistsAsync(MySqlConnection connection, MySqlTransaction transaction, int itemId)
	{
		MySqlCommand command = new MySqlCommand("SELECT 1 FROM iteminfo WHERE id=@item LIMIT 1", connection, transaction);
		bool result;
		try
		{
			command.Parameters.AddWithValue("@item", itemId);
			result = await command.ExecuteScalarAsync() != null;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<bool> IsStorageSlotOccupiedAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, ushort slot)
	{
		MySqlCommand command = new MySqlCommand("SELECT 1 FROM useriteminfo WHERE userid=@u AND characterid=0 AND slot=@slot LIMIT 1", connection, transaction);
		bool result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			command.Parameters.AddWithValue("@slot", slot);
			result = await command.ExecuteScalarAsync() != null;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task RemovePendingPresentAsync(MySqlConnection connection, MySqlTransaction transaction, int pendingId, int userId)
	{
		MySqlCommand command = new MySqlCommand("DELETE FROM pendingpresents WHERE id=@id AND user_id=@u", connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@id", pendingId);
			command.Parameters.AddWithValue("@u", userId);
			if (await command.ExecuteNonQueryAsync() != 1)
			{
				throw new InvalidOperationException("O presente mudou durante a transacao.");
			}
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	public async Task SynchronizeQuestCatalogAsync(QuestCatalog catalog)
	{
		MySqlConnection connection = new MySqlConnection(_conn);
		try
		{
			await connection.OpenAsync();
			await Exec(connection, "CREATE TABLE IF NOT EXISTS questdefinition_v925 (id INT NOT NULL PRIMARY KEY,description_text VARCHAR(1024) NOT NULL,quest_type TINYINT UNSIGNED NOT NULL,condition_value INT NOT NULL,limit_hours TINYINT UNSIGNED NOT NULL,exp_reward INT UNSIGNED NOT NULL,gold_reward INT UNSIGNED NOT NULL,event_point INT UNSIGNED NOT NULL,constant_value INT NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
			await Exec(connection, "CREATE TABLE IF NOT EXISTS tutorialquestdefinition_v925 (id INT NOT NULL PRIMARY KEY,description_text VARCHAR(1024) NOT NULL,info_text TEXT NOT NULL,position_text VARCHAR(512) NOT NULL,exp_reward INT UNSIGNED NOT NULL,gold_reward INT UNSIGNED NOT NULL,event_point INT UNSIGNED NOT NULL) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
			await Exec(connection, "CREATE TABLE IF NOT EXISTS tutorialquestreward_v925 (quest_id INT NOT NULL,item_id INT NOT NULL,item_level TINYINT UNSIGNED NOT NULL,limit_time INT UNSIGNED NOT NULL,repost TINYINT(1) NOT NULL,post_message VARCHAR(512) NOT NULL,PRIMARY KEY(quest_id,item_id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
			await EnsureQuestProgressSchemaAsync(connection);
			MySqlCommand quest = new MySqlCommand("INSERT INTO questdefinition_v925(id,description_text,quest_type,condition_value,limit_hours,exp_reward,gold_reward,event_point,constant_value) VALUES(@id,@desc,@type,@condition,@hours,@exp,@gold,@event,@constant) ON DUPLICATE KEY UPDATE description_text=VALUES(description_text),quest_type=VALUES(quest_type),condition_value=VALUES(condition_value),limit_hours=VALUES(limit_hours),exp_reward=VALUES(exp_reward),gold_reward=VALUES(gold_reward),event_point=VALUES(event_point),constant_value=VALUES(constant_value)", connection);
			try
			{
				foreach (QuestDefinition quest2 in catalog.Quests)
				{
					quest.Parameters.Clear();
					quest.Parameters.AddWithValue("@id", quest2.Id);
					quest.Parameters.AddWithValue("@desc", quest2.Description);
					quest.Parameters.AddWithValue("@type", quest2.Type);
					quest.Parameters.AddWithValue("@condition", quest2.Condition);
					quest.Parameters.AddWithValue("@hours", quest2.LimitTimeHours);
					quest.Parameters.AddWithValue("@exp", quest2.Exp);
					quest.Parameters.AddWithValue("@gold", quest2.Gold);
					quest.Parameters.AddWithValue("@event", quest2.EventPoint);
					quest.Parameters.AddWithValue("@constant", quest2.Constant);
					await quest.ExecuteNonQueryAsync();
				}
				MySqlCommand tutorial = new MySqlCommand("INSERT INTO tutorialquestdefinition_v925(id,description_text,info_text,position_text,exp_reward,gold_reward,event_point) VALUES(@id,@desc,@info,@position,@exp,@gold,@event) ON DUPLICATE KEY UPDATE description_text=VALUES(description_text),info_text=VALUES(info_text),position_text=VALUES(position_text),exp_reward=VALUES(exp_reward),gold_reward=VALUES(gold_reward),event_point=VALUES(event_point)", connection);
				try
				{
					foreach (TutorialQuestDefinition tutorialQuest in catalog.TutorialQuests)
					{
						tutorial.Parameters.Clear();
						tutorial.Parameters.AddWithValue("@id", tutorialQuest.Id);
						tutorial.Parameters.AddWithValue("@desc", tutorialQuest.Description);
						tutorial.Parameters.AddWithValue("@info", tutorialQuest.Info);
						tutorial.Parameters.AddWithValue("@position", tutorialQuest.Position);
						tutorial.Parameters.AddWithValue("@exp", tutorialQuest.Exp);
						tutorial.Parameters.AddWithValue("@gold", tutorialQuest.Gold);
						tutorial.Parameters.AddWithValue("@event", tutorialQuest.EventPoint);
						await tutorial.ExecuteNonQueryAsync();
					}
					MySqlCommand reward = new MySqlCommand("INSERT INTO tutorialquestreward_v925(quest_id,item_id,item_level,limit_time,repost,post_message) VALUES(@quest,@item,@level,@time,@repost,@message) ON DUPLICATE KEY UPDATE item_level=VALUES(item_level),limit_time=VALUES(limit_time),repost=VALUES(repost),post_message=VALUES(post_message)", connection);
					try
					{
						foreach (QuestReward tutorialReward in catalog.TutorialRewards)
						{
							reward.Parameters.Clear();
							reward.Parameters.AddWithValue("@quest", tutorialReward.QuestId);
							reward.Parameters.AddWithValue("@item", tutorialReward.ItemId);
							reward.Parameters.AddWithValue("@level", tutorialReward.Level);
							reward.Parameters.AddWithValue("@time", tutorialReward.LimitTime);
							reward.Parameters.AddWithValue("@repost", tutorialReward.Repost);
							reward.Parameters.AddWithValue("@message", tutorialReward.PostMessage);
							await reward.ExecuteNonQueryAsync();
						}
					}
					finally
					{
						if (reward != null)
						{
							await reward.DisposeAsync();
						}
					}
				}
				finally
				{
					if (tutorial != null)
					{
						await tutorial.DisposeAsync();
					}
				}
			}
			finally
			{
				if (quest != null)
				{
					await quest.DisposeAsync();
				}
			}
		}
		finally
		{
			if (connection != null)
			{
				await connection.DisposeAsync();
			}
		}
	}

	private static Task EnsureQuestProgressSchemaAsync(MySqlConnection connection)
	{
		return Exec(connection, "CREATE TABLE IF NOT EXISTS characterquest_v925 (character_id INT NOT NULL PRIMARY KEY,usergameinfo_id INT NOT NULL,quest_id INT NOT NULL,progress INT NOT NULL,goal INT NOT NULL,expiry_marker BIGINT NOT NULL,KEY idx_characterquest_user(usergameinfo_id)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
	}

	public async Task<ActiveQuest?> LoadActiveQuestAsync(int characterId)
	{
		if (characterId <= 0)
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ActiveQuest? result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT quest_id,progress,goal,expiry_marker FROM characterquest_v925 WHERE character_id=@c", connection);
				ActiveQuest? activeQuest2;
				try
				{
					command.Parameters.AddWithValue("@c", characterId);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					ActiveQuest? activeQuest;
					try
					{
						activeQuest = ((await reader.ReadAsync()) ? new ActiveQuest?(new ActiveQuest(reader.GetInt32(0), reader.GetInt32(1), reader.GetInt32(2), reader.GetInt64(3))) : null);
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
					activeQuest2 = activeQuest;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = activeQuest2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("quest", "LoadActiveQuestAsync(char={0}): {1}", characterId, ex.Message);
			return null;
		}
	}

	public async Task<QuestRegisterStatus> RegisterScrollQuestAsync(QuestOwner owner, StorageItem scroll, ActiveQuest quest, long nowMarker)
	{
		if (owner.UserId <= 0 || owner.CharacterId <= 0 || scroll.Id <= 0)
		{
			return QuestRegisterStatus.Failed;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			QuestRegisterStatus result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				QuestRegisterStatus questRegisterStatus;
				try
				{
					if (await HasOpenQuestAsync(connection, transaction, owner.CharacterId, nowMarker))
					{
						await transaction.RollbackAsync();
						questRegisterStatus = QuestRegisterStatus.Ongoing;
					}
					else if (!(await AllLiveAsync(connection, transaction, owner.UserId, scroll)))
					{
						await transaction.RollbackAsync();
						questRegisterStatus = QuestRegisterStatus.Failed;
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, scroll.Id, owner.UserId);
						await ExecuteCountAsync(connection, transaction, "REPLACE INTO characterquest_v925(character_id,usergameinfo_id,quest_id,progress,goal,expiry_marker) VALUES(@c,@u,@q,0,@goal,@expiry)", ("@c", owner.CharacterId), ("@u", owner.UserId), ("@q", quest.QuestId), ("@goal", quest.Goal), ("@expiry", quest.ExpiryMarker));
						await transaction.CommitAsync();
						Log.Ok("quest", "pergamino {0}: user={1} char={2} misión {3} meta {4}", scroll.ItemId, owner.UserId, owner.CharacterId, quest.QuestId, quest.Goal);
						questRegisterStatus = QuestRegisterStatus.Registered;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = questRegisterStatus;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("quest", "RegisterScrollQuestAsync(user={0}, fila={1}): {2}", owner.UserId, scroll.Id, ex.Message);
			return QuestRegisterStatus.Failed;
		}
	}

	private static async Task<bool> HasOpenQuestAsync(MySqlConnection connection, MySqlTransaction transaction, int characterId, long nowMarker)
	{
		MySqlCommand command = new MySqlCommand("SELECT COUNT(*) FROM characterquest_v925 WHERE character_id=@c AND expiry_marker>@now FOR UPDATE", connection, transaction);
		bool result;
		try
		{
			command.Parameters.AddWithValue("@c", characterId);
			command.Parameters.AddWithValue("@now", nowMarker);
			result = Convert.ToInt64(await command.ExecuteScalarAsync()) > 0;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	public async Task<bool> SaveQuestProgressAsync(int characterId, ActiveQuest quest)
	{
		_ = 3;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("UPDATE characterquest_v925 SET progress=@p WHERE character_id=@c AND quest_id=@q AND progress<@p", connection);
				bool flag;
				try
				{
					command.Parameters.AddWithValue("@p", quest.Progress);
					command.Parameters.AddWithValue("@c", characterId);
					command.Parameters.AddWithValue("@q", quest.QuestId);
					flag = await command.ExecuteNonQueryAsync() == 1;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("quest", "SaveQuestProgressAsync(char={0}): {1}", characterId, ex.Message);
			return false;
		}
	}

	public async Task<bool> AbandonQuestAsync(int characterId)
	{
		_ = 3;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("DELETE FROM characterquest_v925 WHERE character_id=@c", connection);
				bool flag;
				try
				{
					command.Parameters.AddWithValue("@c", characterId);
					await command.ExecuteNonQueryAsync();
					flag = true;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("quest", "AbandonQuestAsync(char={0}): {1}", characterId, ex.Message);
			return false;
		}
	}

	public async Task<bool> ClaimQuestRewardAsync(QuestOwner owner, ActiveQuest quest, QuestPayout payout)
	{
		_ = 7;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool flag;
				try
				{
					if (await ExecuteCountAsync(connection, transaction, "DELETE FROM characterquest_v925 WHERE character_id=@c AND quest_id=@q AND progress>=goal", ("@c", owner.CharacterId), ("@q", quest.QuestId)) != 1)
					{
						await transaction.RollbackAsync();
						flag = false;
					}
					else
					{
						await PayQuestAsync(connection, transaction, owner, payout);
						await transaction.CommitAsync();
						Log.Ok("quest", "premio de misión {0}: user={1} char={2} exp {3}->{4} oro +{5} correo {6}", quest.QuestId, owner.UserId, owner.CharacterId, payout.Before.Exp, payout.After.Exp, payout.Gold, payout.Presents.Count);
						flag = true;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("quest", "ClaimQuestRewardAsync(char={0}, misión={1}): {2}", owner.CharacterId, quest.QuestId, ex.Message);
			return false;
		}
	}

	private static async Task PayQuestAsync(MySqlConnection connection, MySqlTransaction transaction, QuestOwner owner, QuestPayout payout)
	{
		if (await ExecuteCountAsync(connection, transaction, "UPDATE characterinfo SET exp=@exp,level=@level,levelpoint=@points WHERE id=@char AND userid=@u AND exp=@before AND level=@beforeLevel", ("@exp", payout.After.Exp), ("@level", payout.After.Level), ("@points", payout.After.LevelPoint), ("@char", owner.CharacterId), ("@u", owner.UserId), ("@before", payout.Before.Exp), ("@beforeLevel", payout.Before.Level)) != 1)
		{
			throw new InvalidOperationException("Personaje cambió durante la transacción.");
		}
		if (await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET gold=gold+@g WHERE id=@u", ("@g", payout.Gold), ("@u", owner.UserId)) != 1)
		{
			throw new InvalidOperationException("Cuenta de la misión no encontrada.");
		}
		foreach (QuestPresent present in payout.Presents)
		{
			await InsertQuestPresentAsync(connection, transaction, owner.UserId, present);
		}
	}

	private static async Task InsertQuestPresentAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, QuestPresent present)
	{
		MySqlCommand insert = new MySqlCommand("INSERT INTO pendingpresents(present_id,user_id,added_time,level,limittime,periodstart,exp,sender_char,note,posted) VALUES(@item,@u,NOW(),@level,@limit,@start,0,'Quest',@note,@posted)", connection, transaction);
		try
		{
			insert.Parameters.AddWithValue("@item", present.ItemId);
			insert.Parameters.AddWithValue("@u", userId);
			insert.Parameters.AddWithValue("@level", present.Level);
			insert.Parameters.AddWithValue("@limit", present.LimitMarker);
			insert.Parameters.AddWithValue("@start", present.PeriodStart);
			insert.Parameters.AddWithValue("@note", present.Note);
			insert.Parameters.AddWithValue("@posted", (!present.Repost) ? 1 : 0);
			await insert.ExecuteNonQueryAsync();
			await ExecuteCountAsync(connection, transaction, "INSERT INTO logpresent(pending_id,present_id,sender_id,user_id,present_time) VALUES(@pending,@item,@u,@u,NOW())", ("@pending", insert.LastInsertedId), ("@item", present.ItemId), ("@u", userId));
		}
		finally
		{
			if (insert != null)
			{
				await insert.DisposeAsync();
			}
		}
	}

	private static async Task EnsureRCashSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "ALTER TABLE cash ADD COLUMN IF NOT EXISTS rcash INT NOT NULL DEFAULT 0");
	}

	internal static string SpendableCashUpdateSql(string totalParameter)
	{
		return $"UPDATE cash SET cash=IF({totalParameter}>=cash+rcash,{totalParameter}-rcash,LEAST(cash,{totalParameter})),rcash={totalParameter}-cash WHERE id=@account";
	}

	internal static string RealCashUpdateSql(string totalParameter)
	{
		return $"UPDATE cash SET cash={totalParameter}-rcash WHERE id=@account AND {totalParameter}-rcash>=0";
	}

	private static async Task<int> LockedRealCashAsync(MySqlConnection connection, MySqlTransaction transaction, string accountId)
	{
		MySqlCommand command = new MySqlCommand("SELECT cash FROM cash WHERE id=@account FOR UPDATE", connection, transaction);
		int result;
		try
		{
			command.Parameters.AddWithValue("@account", accountId);
			object obj = await command.ExecuteScalarAsync();
			result = ((obj == null) ? (-1) : Convert.ToInt32(obj));
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task UpdateRealCashAsync(MySqlConnection connection, MySqlTransaction transaction, string accountId, int balance)
	{
		MySqlCommand command = new MySqlCommand(RealCashUpdateSql("@balance"), connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@balance", balance);
			command.Parameters.AddWithValue("@account", accountId);
			if (await command.ExecuteNonQueryAsync() != 1)
			{
				throw new InvalidOperationException("Cash real cambió durante la compra limitada.");
			}
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	public async Task<CashWallet> LoadCashWalletAsync(string accountId)
	{
		_ = 5;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			CashWallet result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT cash,rcash FROM cash WHERE id=@id", connection);
				CashWallet cashWallet2;
				try
				{
					command.Parameters.AddWithValue("@id", accountId);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					CashWallet cashWallet;
					try
					{
						cashWallet = ((await reader.ReadAsync()) ? new CashWallet(reader.GetInt32(0), reader.GetInt32(1)) : default(CashWallet));
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
					cashWallet2 = cashWallet;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = cashWallet2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadCashWalletAsync('{0}'): {1}", accountId, ex.Message);
			return default(CashWallet);
		}
	}

	public async Task<RCashRedeemResult> RedeemRCashItemAsync(int userId, string accountId, StorageItem item, RCashReward reward)
	{
		if (userId <= 0 || item.Id <= 0 || reward.RCash < 0 || reward.Gold < 0 || reward.RCash + reward.Gold <= 0)
		{
			return new RCashRedeemResult(Success: false);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			RCashRedeemResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				RCashRedeemResult rCashRedeemResult;
				try
				{
					bool? posted = null;
					int limit = 0;
					MySqlCommand command = new MySqlCommand("SELECT postmark,limittime FROM useriteminfo WHERE id=@row AND userid=@u AND characterid=0 AND itemid=@item FOR UPDATE", connection, transaction);
					try
					{
						command.Parameters.AddWithValue("@row", item.Id);
						command.Parameters.AddWithValue("@u", userId);
						command.Parameters.AddWithValue("@item", item.ItemId);
						MySqlDataReader reader = await command.ExecuteReaderAsync();
						try
						{
							if (await reader.ReadAsync())
							{
								posted = reader.GetInt32(0) != 0;
								limit = reader.GetInt32(1);
							}
						}
						finally
						{
							if (reader != null)
							{
								await reader.DisposeAsync();
							}
						}
					}
					finally
					{
						if (command != null)
						{
							await command.DisposeAsync();
						}
					}
					command = new MySqlCommand("SELECT ((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))", connection, transaction);
					long now;
					try
					{
						now = Convert.ToInt64(await command.ExecuteScalarAsync());
					}
					finally
					{
						if (command != null)
						{
							await command.DisposeAsync();
						}
					}
					if (!posted.HasValue || InventoryTimeRules.IsExpired(limit, now) || (RCashRules.RequiresPost(item.ItemId) && posted == false))
					{
						await transaction.RollbackAsync();
						rCashRedeemResult = new RCashRedeemResult(Success: false);
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, item.Id, userId);
						await ExecuteCountAsync(connection, transaction, "INSERT IGNORE INTO cash(id,cash) VALUES(@account,0)", ("@account", accountId));
						bool flag = await ExecuteCountAsync(connection, transaction, "UPDATE cash SET rcash=rcash+@amount WHERE id=@account", ("@amount", reward.RCash), ("@account", accountId)) != 1;
						if (!flag)
						{
							flag = await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET gold=gold+@gold WHERE id=@u", ("@gold", reward.Gold), ("@u", userId)) != 1;
						}
						if (flag)
						{
							throw new InvalidOperationException("Cartera no encontrada.");
						}
						await transaction.CommitAsync();
						Log.Ok("shop", "R.Cash: user={0} usó {1} (fila {2}) +{3} R.Cash +{4} oro", userId, item.ItemId, item.Id, reward.RCash, reward.Gold);
						rCashRedeemResult = new RCashRedeemResult(Success: true, reward);
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = rCashRedeemResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "RedeemRCashItemAsync(user={0}, fila={1}): {2}", userId, item.Id, ex.Message);
			return new RCashRedeemResult(Success: false);
		}
	}

	private static Task EnsureReferralSchemaAsync(MySqlConnection connection)
	{
		return Exec(connection, "CREATE TABLE IF NOT EXISTS referral (userid INT NOT NULL PRIMARY KEY, referrer_userid INT NOT NULL, referrer_name VARCHAR(32) NOT NULL, registered DATETIME NOT NULL)");
	}

	public async Task<ReferralStatus> RegisterReferralAsync(int userId, string referrerName, IReadOnlyList<int> newcomerGifts, IReadOnlyList<int> referrerGifts)
	{
		if (userId <= 0 || referrerName.Length == 0)
		{
			return ReferralStatus.Failed;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ReferralStatus result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				ReferralStatus referralStatus2;
				try
				{
					MySqlCommand lookup = new MySqlCommand("SELECT userid FROM characterinfo WHERE name=@n AND auth<>10 LIMIT 1", connection, transaction);
					ReferralStatus referralStatus;
					try
					{
						lookup.Parameters.AddWithValue("@n", referrerName);
						object obj = await lookup.ExecuteScalarAsync();
						if (obj == null || obj is DBNull)
						{
							referralStatus = ReferralStatus.NoSuchCharacter;
						}
						else
						{
							int referrerId = Convert.ToInt32(obj);
							if (referrerId == userId)
							{
								referralStatus = ReferralStatus.Yourself;
							}
							else if (await ExecuteCountAsync(connection, transaction, "INSERT IGNORE INTO referral(userid,referrer_userid,referrer_name,registered) VALUES(@u,@r,@n,NOW())", ("@u", userId), ("@r", referrerId), ("@n", referrerName)) != 1)
							{
								referralStatus = ReferralStatus.AlreadyRegistered;
							}
							else
							{
								foreach (int newcomerGift in newcomerGifts)
								{
									await InsertPackagePresentAsync(connection, transaction, userId, newcomerGift);
								}
								foreach (int referrerGift in referrerGifts)
								{
									await InsertPackagePresentAsync(connection, transaction, referrerId, referrerGift);
								}
								await transaction.CommitAsync();
								referralStatus = ReferralStatus.Registered;
							}
						}
					}
					finally
					{
						if (lookup != null)
						{
							await lookup.DisposeAsync();
						}
					}
					referralStatus2 = referralStatus;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = referralStatus2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("event", "RegisterReferralAsync(user={0}, recomendador='{1}'): {2}", userId, referrerName, ex.Message);
			return ReferralStatus.Failed;
		}
	}

	private static async Task EnsureRefineSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, string.Concat("CREATE TABLE IF NOT EXISTS userrefine (userid INT NOT NULL PRIMARY KEY,points INT NOT NULL DEFAULT 0,rolls INT NOT NULL DEFAULT 0,", string.Concat(from i in Enumerable.Range(0, DecomposeRules.Materials.Length)
			select $"m{i} INT NOT NULL DEFAULT 0,"), "updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP) ENGINE=InnoDB"));
	}

	public async Task<RefineState> LoadRefineStateAsync(int userId)
	{
		_ = 2;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			RefineState result;
			try
			{
				await connection.OpenAsync();
				result = await ReadRefineStateAsync(connection, null, userId, forUpdate: false);
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadRefineStateAsync({0}): {1}", userId, ex.Message);
			return RefineState.Empty;
		}
	}

	public async Task<RefineState?> ApplyRefineAsync(RefineCommand request)
	{
		if (request.UserId > 0)
		{
			StorageItem consumed2 = request.Consumed;
			if ((object)consumed2 == null || consumed2.Id > 0)
			{
				try
				{
					MySqlConnection connection = new MySqlConnection(_conn);
					RefineState result;
					try
					{
						await connection.OpenAsync();
						MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
						RefineState refineState;
						try
						{
							int level = 0;
							StorageItem consumed = request.Consumed;
							if ((object)consumed == null)
							{
								goto IL_0412;
							}
							StoredItem stored = await LoadStoredItemAsync(connection, transaction, request.UserId, consumed.Id, consumed.ItemId);
							bool flag = stored == null;
							if (!flag)
							{
								flag = !(await AllLiveAsync(connection, transaction, request.UserId, consumed));
							}
							if (!flag)
							{
								level = stored.Level;
								goto IL_0412;
							}
							refineState = await RollbackRefineAsync(transaction);
							goto end_IL_01c2;
							IL_0412:
							RefineState arg = await ReadRefineStateAsync(connection, transaction, request.UserId, forUpdate: true);
							RefineState next = request.Change(arg, level);
							if (next == null)
							{
								refineState = await RollbackRefineAsync(transaction);
							}
							else
							{
								await SaveRefineStateAsync(connection, transaction, request.UserId, next);
								StorageItem consumed3 = request.Consumed;
								if ((object)consumed3 != null)
								{
									await DeleteInventoryItemAsync(connection, transaction, consumed3.Id, request.UserId);
								}
								DevelopRecipe post = request.Post;
								if ((object)post != null)
								{
									await InsertDevelopPresentAsync(connection, transaction, request.UserId, post);
								}
								await transaction.CommitAsync();
								refineState = next;
							}
							end_IL_01c2:;
						}
						finally
						{
							if (transaction != null)
							{
								await transaction.DisposeAsync();
							}
						}
						result = refineState;
					}
					finally
					{
						if (connection != null)
						{
							await connection.DisposeAsync();
						}
					}
					return result;
				}
				catch (Exception ex)
				{
					Log.Error("refine", "ApplyRefineAsync(user={0}, fila={1}): {2}", request.UserId, request.Consumed?.Id ?? 0, ex.Message);
					return null;
				}
			}
		}
		return null;
	}

	public async Task<bool> SetStorageItemLevelAsync(int userId, StorageItem item, int newLevel)
	{
		_ = 3;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("UPDATE useriteminfo SET level=@new WHERE id=@id AND userid=@u AND characterid=0 AND itemid=@item AND level=@old", connection);
				bool flag;
				try
				{
					command.Parameters.AddWithValue("@new", newLevel);
					command.Parameters.AddWithValue("@old", item.Level);
					command.Parameters.AddWithValue("@id", item.Id);
					command.Parameters.AddWithValue("@u", userId);
					command.Parameters.AddWithValue("@item", item.ItemId);
					flag = await command.ExecuteNonQueryAsync() == 1;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("refine", "SetStorageItemLevelAsync(user={0}, fila={1}): {2}", userId, item.Id, ex.Message);
			return false;
		}
	}

	private static async Task<RefineState?> RollbackRefineAsync(MySqlTransaction transaction)
	{
		await transaction.RollbackAsync();
		return null;
	}

	private static async Task<RefineState> ReadRefineStateAsync(MySqlConnection connection, MySqlTransaction? transaction, int userId, bool forUpdate)
	{
		MySqlCommand command = new MySqlCommand("SELECT points,rolls," + MaterialColumns + " FROM userrefine WHERE userid=@u" + (forUpdate ? " FOR UPDATE" : ""), connection, transaction);
		RefineState result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			RefineState refineState;
			try
			{
				if (!(await reader.ReadAsync()))
				{
					refineState = RefineState.Empty;
				}
				else
				{
					int[] array = new int[DecomposeRules.Materials.Length];
					for (int i = 0; i < array.Length; i++)
					{
						array[i] = reader.GetInt32(2 + i);
					}
					refineState = new RefineState(reader.GetInt32(0), reader.GetInt32(1), array);
				}
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = refineState;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task SaveRefineStateAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, RefineState state)
	{
		string value = string.Join(",", from i in Enumerable.Range(0, state.Materials.Length)
			select "@m" + i);
		string value2 = string.Join(",", from i in Enumerable.Range(0, state.Materials.Length)
			select $"m{i}=@m{i}");
		MySqlCommand command = new MySqlCommand($"INSERT INTO userrefine (userid,points,rolls,{MaterialColumns}) VALUES (@u,@p,@r,{value}) ON DUPLICATE KEY UPDATE points=@p,rolls=@r,{value2}", connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			command.Parameters.AddWithValue("@p", state.Points);
			command.Parameters.AddWithValue("@r", state.Rolls);
			for (int j = 0; j < state.Materials.Length; j++)
			{
				command.Parameters.AddWithValue("@m" + j, state.Materials[j]);
			}
			await command.ExecuteNonQueryAsync();
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private static async Task EnsureSocketSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "CREATE TABLE IF NOT EXISTS useritemsocket (row_id INT NOT NULL PRIMARY KEY,userid INT NOT NULL,s0 SMALLINT UNSIGNED NOT NULL DEFAULT 0,s1 SMALLINT UNSIGNED NOT NULL DEFAULT 0,s2 SMALLINT UNSIGNED NOT NULL DEFAULT 0,s3 SMALLINT UNSIGNED NOT NULL DEFAULT 0,s4 SMALLINT UNSIGNED NOT NULL DEFAULT 0,s5 SMALLINT UNSIGNED NOT NULL DEFAULT 0,KEY ix_useritemsocket_user (userid)) ENGINE=InnoDB");
	}

	public async Task<Dictionary<int, ushort[]>> LoadItemSocketsAsync(int userId)
	{
		Dictionary<int, ushort[]> sockets = new Dictionary<int, ushort[]>();
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("SELECT s.row_id,s.s0,s.s1,s.s2,s.s3,s.s4,s.s5 FROM useritemsocket s JOIN useriteminfo i ON i.id=s.row_id AND i.userid=s.userid WHERE s.userid=@u", connection);
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					try
					{
						while (await reader.ReadAsync())
						{
							sockets[reader.GetInt32(0)] = ReadSockets(reader, 1);
						}
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("db", "LoadItemSocketsAsync({0}): {1}", userId, ex.Message);
		}
		return sockets;
	}

	public async Task<ushort[]?> ApplySocketAsync(SocketCommand request)
	{
		if (request.UserId <= 0 || !DistinctRows(request.Tool, request.Target))
		{
			return null;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ushort[] result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				ushort[] array;
				try
				{
					ushort[] sockets = await LoadSocketsForUpdateAsync(connection, transaction, request.Target.Id);
					if (!(await AllLiveAsync(connection, transaction, request.UserId, request.Tool, request.Target)) || sockets[request.Index] != request.Decision.Expected)
					{
						await transaction.RollbackAsync();
						array = null;
					}
					else
					{
						if (request.Decision.ChangesSocket)
						{
							sockets[request.Index] = request.Decision.Value;
							await SaveSocketsAsync(connection, transaction, request.UserId, request.Target.Id, sockets);
						}
						await DeleteInventoryItemAsync(connection, transaction, request.Tool.Id, request.UserId);
						await transaction.CommitAsync();
						Log.Ok("shop", "Socket: user={0} fila={1} ({2}) zócalo {3} {4}->{5} res={6} (herramienta {7} fila {8})", request.UserId, request.Target.Id, request.Target.ItemId, request.Index, request.Decision.Expected, sockets[request.Index], request.Decision.Result, request.Tool.ItemId, request.Tool.Id);
						array = sockets;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = array;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "ApplySocketAsync(user={0}, fila={1}): {2}", request.UserId, request.Target.Id, ex.Message);
			return null;
		}
	}

	private static async Task<ushort[]> LoadSocketsForUpdateAsync(MySqlConnection connection, MySqlTransaction transaction, int rowId)
	{
		MySqlCommand command = new MySqlCommand("SELECT s0,s1,s2,s3,s4,s5 FROM useritemsocket WHERE row_id=@row FOR UPDATE", connection, transaction);
		ushort[] result;
		try
		{
			command.Parameters.AddWithValue("@row", rowId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			ushort[] array;
			try
			{
				array = ((await reader.ReadAsync()) ? ReadSockets(reader, 0) : new ushort[6]);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = array;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task SaveSocketsAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int rowId, ushort[] sockets)
	{
		MySqlCommand command = new MySqlCommand("INSERT INTO useritemsocket (row_id,userid,s0,s1,s2,s3,s4,s5) VALUES (@row,@u,@s0,@s1,@s2,@s3,@s4,@s5) ON DUPLICATE KEY UPDATE s0=@s0,s1=@s1,s2=@s2,s3=@s3,s4=@s4,s5=@s5", connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@row", rowId);
			command.Parameters.AddWithValue("@u", userId);
			for (int i = 0; i < 6; i++)
			{
				command.Parameters.AddWithValue("@s" + i, sockets[i]);
			}
			await command.ExecuteNonQueryAsync();
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private static ushort[] ReadSockets(MySqlDataReader reader, int first)
	{
		ushort[] array = new ushort[6];
		for (int i = 0; i < array.Length; i++)
		{
			array[i] = Convert.ToUInt16(reader.GetValue(first + i));
		}
		return array;
	}

	public async Task<StageLevelFreeResult> PurchaseStageLevelFreeAsync(int userId, string accountId, int characterId)
	{
		if (userId <= 0 || characterId <= 0 || string.IsNullOrWhiteSpace(accountId))
		{
			return new StageLevelFreeResult(StageEntitlementStatus.Failed);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			StageLevelFreeResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				StageLevelFreeResult stageLevelFreeResult;
				try
				{
					StageLevelFreeAccount account = await LoadStageLevelFreeAccountAsync(connection, transaction, userId, accountId, characterId);
					if (account == null)
					{
						stageLevelFreeResult = await RollbackStageLevelFreeAsync(transaction, StageEntitlementStatus.Failed);
					}
					else
					{
						ItemOffer offer = await LoadItemOfferAsync(connection, transaction, 10014);
						if (offer == null || !offer.PayCash || offer.Price <= 0)
						{
							stageLevelFreeResult = await RollbackStageLevelFreeAsync(transaction, StageEntitlementStatus.Failed, account);
						}
						else if (account.Cash < offer.Price)
						{
							stageLevelFreeResult = await RollbackStageLevelFreeAsync(transaction, StageEntitlementStatus.InsufficientCash, account);
						}
						else if (!InventoryEntitlementRules.CanPurchaseStageLevelFree(account.MinuteMarker, account.NowMarker))
						{
							stageLevelFreeResult = await RollbackStageLevelFreeAsync(transaction, StageEntitlementStatus.NotEligible, account);
						}
						else
						{
							if (await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET stagelevelfree=@now WHERE id=@u AND stagelevelfree=@current", ("@now", account.NowMarker), ("@u", userId), ("@current", account.MinuteMarker)) != 1)
							{
								throw new InvalidOperationException("Stage Level Free mudou durante a compra.");
							}
							int nextCash = account.Cash - offer.Price;
							await UpdateWalletAsync(connection, transaction, userId, accountId, gold: false, nextCash);
							await WriteEconomyLedgerAsync(connection, transaction, new EconomyLedgerEntry(userId, characterId, 10014, offer.Price, account.Cash, nextCash, Cash: true, EconomyLedgerKind.Purchase, 0, 0L));
							int[] presents = await GrantRandomPresentAsync(connection, transaction, userId, account.CharacterClass, offer.Price, couponUsed: false);
							await transaction.CommitAsync();
							stageLevelFreeResult = new StageLevelFreeResult(StageEntitlementStatus.Success, account.Gold, nextCash, checked((uint)account.NowMarker), presents);
						}
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = stageLevelFreeResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "PurchaseStageLevelFreeAsync(user={0}, char={1}): {2}", userId, characterId, ex.Message);
			return new StageLevelFreeResult(StageEntitlementStatus.Failed);
		}
	}

	public async Task<StageLevelFreeResult> UseStageLevelFreeItemAsync(int userId, StorageItem item)
	{
		if (userId <= 0 || item.Id <= 0)
		{
			return new StageLevelFreeResult(StageEntitlementStatus.Failed);
		}
		checked
		{
			try
			{
				MySqlConnection connection = new MySqlConnection(_conn);
				StageLevelFreeResult result;
				try
				{
					await connection.OpenAsync();
					MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
					StageLevelFreeResult stageLevelFreeResult;
					try
					{
						(long Current, long Now)? marker = null;
						MySqlCommand select = new MySqlCommand("SELECT stagelevelfree,((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())) FROM usergameinfo WHERE id=@u FOR UPDATE", connection, transaction);
						try
						{
							select.Parameters.AddWithValue("@u", userId);
							MySqlDataReader reader = await select.ExecuteReaderAsync();
							try
							{
								if (await reader.ReadAsync())
								{
									marker = (reader.GetInt64(0), reader.GetInt64(1));
								}
							}
							finally
							{
								if (reader != null)
								{
									await reader.DisposeAsync();
								}
							}
						}
						finally
						{
							if (select != null)
							{
								await select.DisposeAsync();
							}
						}
						if (marker.HasValue)
						{
							var (current, now) = marker.GetValueOrDefault();
							if (!InventoryEntitlementRules.CanPurchaseStageLevelFree(current, now))
							{
								await transaction.RollbackAsync();
								stageLevelFreeResult = new StageLevelFreeResult(StageEntitlementStatus.NotEligible, 0, 0, (uint)current);
							}
							else if (!(await AllLiveAsync(connection, transaction, userId, item)))
							{
								stageLevelFreeResult = await RollbackStageLevelFreeAsync(transaction, StageEntitlementStatus.Failed);
							}
							else
							{
								await DeleteInventoryItemAsync(connection, transaction, item.Id, userId);
								if (await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET stagelevelfree=@now WHERE id=@u", ("@now", now), ("@u", userId)) != 1)
								{
									throw new InvalidOperationException("Cuenta cambió durante la transacción.");
								}
								await transaction.CommitAsync();
								Log.Ok("shop", "Stage unlimits usado: user={0} fila={1} marcador={2}", userId, item.Id, now);
								stageLevelFreeResult = new StageLevelFreeResult(StageEntitlementStatus.Success, 0, 0, (uint)now);
							}
						}
						else
						{
							stageLevelFreeResult = await RollbackStageLevelFreeAsync(transaction, StageEntitlementStatus.Failed);
						}
					}
					finally
					{
						if (transaction != null)
						{
							await transaction.DisposeAsync();
						}
					}
					result = stageLevelFreeResult;
				}
				finally
				{
					if (connection != null)
					{
						await connection.DisposeAsync();
					}
				}
				return result;
			}
			catch (Exception ex)
			{
				Log.Error("shop", "UseStageLevelFreeItemAsync(user={0}, fila={1}): {2}", userId, item.Id, ex.Message);
				return new StageLevelFreeResult(StageEntitlementStatus.Failed);
			}
		}
	}

	private static async Task<StageLevelFreeAccount?> LoadStageLevelFreeAccountAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, string accountId, int characterId)
	{
		MySqlCommand command = new MySqlCommand("SELECT g.gold,(ca.cash+ca.rcash),g.stagelevelfree,((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())),ch.class FROM usergameinfo g JOIN cash ca ON ca.id=@account JOIN characterinfo ch ON ch.id=@char AND ch.userid=g.id WHERE g.id=@u LIMIT 1 FOR UPDATE", connection, transaction);
		StageLevelFreeAccount result;
		try
		{
			command.Parameters.AddWithValue("@account", accountId);
			command.Parameters.AddWithValue("@char", characterId);
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			StageLevelFreeAccount stageLevelFreeAccount;
			try
			{
				stageLevelFreeAccount = ((await reader.ReadAsync()) ? new StageLevelFreeAccount(reader.GetInt32(0), reader.GetInt32(1), reader.GetInt64(2), reader.GetInt64(3), checked((byte)reader.GetInt32(4))) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = stageLevelFreeAccount;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<StageLevelFreeResult> RollbackStageLevelFreeAsync(MySqlTransaction transaction, StageEntitlementStatus status, StageLevelFreeAccount? account = null)
	{
		await transaction.RollbackAsync();
		return new StageLevelFreeResult(status, account?.Gold ?? 0, account?.Cash ?? 0, checked((uint)(account?.MinuteMarker ?? 0)));
	}

	private static async Task EnsureStageSettlementSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "DELETE old FROM userstageinfo old JOIN userstageinfo keep ON keep.characterid=old.characterid AND keep.stage=old.stage AND (keep.rank>old.rank OR (keep.rank=old.rank AND keep.id<old.id))");
		await Exec(connection, "ALTER TABLE userstageinfo ENGINE=InnoDB");
		await Exec(connection, "ALTER TABLE userstageinfo ADD UNIQUE INDEX IF NOT EXISTS ux_userstageinfo_character_stage (characterid,stage)");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS stage_result_settlement_ledger (run_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,character_id INT NOT NULL,usergameinfo_id INT NOT NULL,stage_id TINYINT UNSIGNED NOT NULL,rank_value TINYINT UNSIGNED NOT NULL,reported_exp INT UNSIGNED NOT NULL,reported_gold INT UNSIGNED NOT NULL,metric_a INT UNSIGNED NOT NULL DEFAULT 0,metric_b INT UNSIGNED NOT NULL DEFAULT 0,metric_c INT UNSIGNED NOT NULL DEFAULT 0,applied_exp INT UNSIGNED NOT NULL,applied_gold INT UNSIGNED NOT NULL,exp_after BIGINT NOT NULL,level_before TINYINT UNSIGNED NOT NULL,level_after TINYINT UNSIGNED NOT NULL,level_point_after TINYINT UNSIGNED NOT NULL,gold_after INT UNSIGNED NOT NULL,best_rank_after TINYINT UNSIGNED NOT NULL,created_at DATETIME(6) NOT NULL,PRIMARY KEY(run_id,character_id)) ENGINE=InnoDB");
		await Exec(connection, "CREATE TABLE IF NOT EXISTS stage_result_cell_settlement_ledger (run_id CHAR(32) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,character_id INT NOT NULL,cell_index TINYINT UNSIGNED NOT NULL,slot_no TINYINT UNSIGNED NOT NULL,row_id INT NOT NULL,item_id INT NOT NULL,reported_exp INT UNSIGNED NOT NULL,applied_exp INT UNSIGNED NOT NULL,level_before TINYINT UNSIGNED NOT NULL,level_after TINYINT UNSIGNED NOT NULL,exp_before BIGINT NOT NULL,exp_after BIGINT NOT NULL,PRIMARY KEY(run_id,character_id,cell_index)) ENGINE=InnoDB");
		await Exec(connection, "ALTER TABLE stage_result_settlement_ledger ADD COLUMN IF NOT EXISTS metric_a INT UNSIGNED NOT NULL DEFAULT 0 AFTER reported_gold");
		await Exec(connection, "ALTER TABLE stage_result_settlement_ledger ADD COLUMN IF NOT EXISTS metric_b INT UNSIGNED NOT NULL DEFAULT 0 AFTER metric_a");
		await Exec(connection, "ALTER TABLE stage_result_settlement_ledger ADD COLUMN IF NOT EXISTS metric_c INT UNSIGNED NOT NULL DEFAULT 0 AFTER metric_b");
	}

	public async Task EnsureStageSettlementSchemaAsync()
	{
		MySqlConnection connection = new MySqlConnection(_conn);
		try
		{
			await connection.OpenAsync();
			await EnsureStageSettlementSchemaAsync(connection);
		}
		finally
		{
			if (connection != null)
			{
				await connection.DisposeAsync();
			}
		}
	}

	public async Task<IReadOnlyList<StageDefinition>> LoadStageCatalogAsync()
	{
		List<StageDefinition> stages = new List<StageDefinition>();
		MySqlConnection connection = new MySqlConnection(_conn);
		IReadOnlyList<StageDefinition> result;
		try
		{
			await connection.OpenAsync();
			MySqlCommand command = new MySqlCommand("SELECT id,maxcharacters,minlevel,maxlevel FROM stageinfo ORDER BY id", connection);
			IReadOnlyList<StageDefinition> readOnlyList2;
			try
			{
				MySqlDataReader reader = await command.ExecuteReaderAsync();
				IReadOnlyList<StageDefinition> readOnlyList;
				try
				{
					while (await reader.ReadAsync())
					{
						int @int = reader.GetInt32(0);
						int int2 = reader.GetInt32(1);
						int int3 = reader.GetInt32(2);
						int int4 = reader.GetInt32(3);
						bool flag = ((@int < 1 || @int > 255) ? true : false);
						bool flag2 = flag;
						if (!flag2)
						{
							bool flag3 = ((int2 < 1 || int2 > 255) ? true : false);
							flag2 = flag3;
						}
						bool flag4 = flag2;
						if (!flag4)
						{
							bool flag3 = ((int3 < 1 || int3 > 255) ? true : false);
							flag4 = flag3;
						}
						bool flag5 = flag4;
						if (!flag5)
						{
							bool flag3 = ((int4 < 1 || int4 > 255) ? true : false);
							flag5 = flag3;
						}
						if (flag5)
						{
							throw new InvalidOperationException($"stageinfo no válido en el stage {@int}.");
						}
						stages.Add(new StageDefinition((byte)@int, (byte)int2, (byte)int3, (byte)int4));
					}
					readOnlyList = stages;
				}
				finally
				{
					if (reader != null)
					{
						await reader.DisposeAsync();
					}
				}
				readOnlyList2 = readOnlyList;
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
			result = readOnlyList2;
		}
		finally
		{
			if (connection != null)
			{
				await connection.DisposeAsync();
			}
		}
		return result;
	}

	public async Task SynchronizeStageCatalogAsync(IReadOnlyList<StageContentDefinition> content)
	{
		ArgumentNullException.ThrowIfNull(content, "content");
		MySqlConnection connection = new MySqlConnection(_conn);
		try
		{
			await connection.OpenAsync();
			MySqlCommand command = new MySqlCommand("INSERT INTO stageinfo(id,maxcharacters,minlevel,maxlevel) VALUES(@id,@players,@min,@max) ON DUPLICATE KEY UPDATE maxcharacters=VALUES(maxcharacters),minlevel=VALUES(minlevel),maxlevel=VALUES(maxlevel)", connection);
			try
			{
				MySqlParameter id = command.Parameters.Add("@id", MySqlDbType.Int32);
				MySqlParameter players = command.Parameters.Add("@players", MySqlDbType.Byte);
				MySqlParameter min = command.Parameters.Add("@min", MySqlDbType.Byte);
				MySqlParameter max = command.Parameters.Add("@max", MySqlDbType.Byte);
				foreach (StageContentDefinition item in content)
				{
					id.Value = item.Id;
					players.Value = item.MaxPlayers;
					min.Value = item.MinLevel;
					max.Value = item.MaxLevel;
					await command.ExecuteNonQueryAsync();
				}
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
		}
		finally
		{
			if (connection != null)
			{
				await connection.DisposeAsync();
			}
		}
	}

	public async Task<StageSettlementResult> SettleStageResultAsync(StageSettlementRequest request)
	{
		if (!IsValidStageSettlement(request))
		{
			return FailedStageSettlement(request.Before);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			StageSettlementResult result2;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync();
				StageSettlementResult stageSettlementResult;
				try
				{
					StageSettlementResult result = await ApplyStageSettlementAsync(connection, transaction, request);
					await transaction.CommitAsync();
					stageSettlementResult = result;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result2 = stageSettlementResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result2;
		}
		catch (Exception ex)
		{
			Log.Error("db", "SettleStageResultAsync({0}/{1}): {2}", request.Identity.RunId, request.Identity.CharacterId, ex.Message);
			return FailedStageSettlement(request.Before);
		}
	}

	private static async Task<StageSettlementResult> ApplyStageSettlementAsync(MySqlConnection connection, MySqlTransaction transaction, StageSettlementRequest request)
	{
		byte bestRank = Math.Max(await ReadStageRankAsync(connection, transaction, request.Identity), request.Award.Rank);
		MySqlCommand insert = BuildStageLedgerInsert(connection, transaction, request, bestRank);
		StageSettlementResult result;
		try
		{
			if (await insert.ExecuteNonQueryAsync() == 0)
			{
				StageSettlementResult replay = await ReadStageReplayAsync(connection, transaction, request);
				await VerifyStageCellReplayAsync(connection, transaction, request);
				result = replay;
			}
			else
			{
				await VerifyStageProgressionAsync(connection, transaction, request);
				await VerifyCellProgressionRowsAsync(connection, transaction, request.Identity.GameInfoId, request.Cells);
				await UpdateStageProgressionAsync(connection, transaction, request, bestRank);
				await UpdateCellProgressionRowsAsync(connection, transaction, request.Cells);
				await InsertStageCellLedgerAsync(connection, transaction, request);
				result = new StageSettlementResult(StageSettlementStatus.Applied, request.Before.Level, request.After, request.GoldAfter, bestRank);
			}
		}
		finally
		{
			if (insert != null)
			{
				await insert.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<byte> ReadStageRankAsync(MySqlConnection connection, MySqlTransaction transaction, StageRunIdentity identity)
	{
		MySqlCommand command = new MySqlCommand("SELECT `rank` FROM userstageinfo WHERE characterid=@char AND stage=@stage FOR UPDATE", connection, transaction);
		byte result;
		try
		{
			command.Parameters.AddWithValue("@char", identity.CharacterId);
			command.Parameters.AddWithValue("@stage", identity.StageId);
			object obj = await command.ExecuteScalarAsync();
			result = (byte)((obj != null) ? checked((byte)Math.Clamp(Convert.ToInt32(obj), 0, 5)) : 0);
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static MySqlCommand BuildStageLedgerInsert(MySqlConnection connection, MySqlTransaction transaction, StageSettlementRequest request, byte bestRank)
	{
		MySqlCommand mySqlCommand = new MySqlCommand("INSERT IGNORE INTO stage_result_settlement_ledger (run_id,character_id,usergameinfo_id,stage_id,rank_value,reported_exp,reported_gold,metric_a,metric_b,metric_c,applied_exp,applied_gold,exp_after,level_before,level_after,level_point_after,gold_after,best_rank_after,created_at) VALUES (@run,@char,@game,@stage,@rank,@reportedExp,@reportedGold,@metricA,@metricB,@metricC,@appliedExp,@appliedGold,@expAfter,@levelBefore,@levelAfter,@pointAfter,@goldAfter,@bestRank,UTC_TIMESTAMP(6))", connection, transaction);
		AddStageParameters(mySqlCommand, request);
		mySqlCommand.Parameters.AddWithValue("@bestRank", bestRank);
		return mySqlCommand;
	}

	private static async Task<StageSettlementResult> ReadStageReplayAsync(MySqlConnection connection, MySqlTransaction transaction, StageSettlementRequest request)
	{
		MySqlCommand command = new MySqlCommand("SELECT usergameinfo_id,stage_id,rank_value,reported_exp,reported_gold,applied_exp,applied_gold,metric_a,metric_b,metric_c,exp_after,level_before,level_after,level_point_after,gold_after,best_rank_after FROM stage_result_settlement_ledger WHERE run_id=@run AND character_id=@char FOR UPDATE", connection, transaction);
		StageSettlementResult result;
		try
		{
			AddStageKey(command, request.Identity);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			StageSettlementResult stageSettlementResult;
			try
			{
				if (!(await reader.ReadAsync()) || reader.GetInt32(0) != request.Identity.GameInfoId || reader.GetByte(1) != request.Identity.StageId || reader.GetByte(2) != request.Award.Rank || reader.GetUInt32(3) != request.Award.ReportedExp || reader.GetUInt32(4) != request.Award.ReportedGold || reader.GetUInt32(5) != request.Award.AppliedExp || reader.GetUInt32(6) != request.Award.AppliedGold || reader.GetUInt32(7) != request.Award.CellExpSlot1 || reader.GetUInt32(8) != request.Award.CellExpSlot2 || reader.GetUInt32(9) != request.Award.CellExpSlot3)
				{
					throw new InvalidOperationException("Replay de stage con contenido diferente.");
				}
				CharacterProgressionState progression = new CharacterProgressionState(reader.GetInt64(10), reader.GetByte(12), reader.GetByte(13));
				stageSettlementResult = new StageSettlementResult(StageSettlementStatus.Replay, reader.GetByte(11), progression, reader.GetUInt32(14), reader.GetByte(15));
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = stageSettlementResult;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task VerifyStageProgressionAsync(MySqlConnection connection, MySqlTransaction transaction, StageSettlementRequest request)
	{
		MySqlCommand character = new MySqlCommand("SELECT exp,level,levelpoint FROM characterinfo WHERE id=@char FOR UPDATE", connection, transaction);
		try
		{
			character.Parameters.AddWithValue("@char", request.Identity.CharacterId);
			MySqlDataReader reader = await character.ExecuteReaderAsync();
			try
			{
				if (!(await reader.ReadAsync()) || reader.GetInt64(0) != request.Before.Exp || reader.GetByte(1) != request.Before.Level || reader.GetInt32(2) != request.Before.LevelPoint)
				{
					throw new InvalidOperationException("Progresión del stage difiere del banco.");
				}
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			MySqlCommand wallet = new MySqlCommand("SELECT gold FROM usergameinfo WHERE id=@game FOR UPDATE", connection, transaction);
			try
			{
				wallet.Parameters.AddWithValue("@game", request.Identity.GameInfoId);
				object obj = await wallet.ExecuteScalarAsync();
				if (obj == null || Convert.ToUInt32(obj) != request.GoldBefore)
				{
					throw new InvalidOperationException("Gold del stage difiere del banco.");
				}
			}
			finally
			{
				if (wallet != null)
				{
					await wallet.DisposeAsync();
				}
			}
		}
		finally
		{
			if (character != null)
			{
				await character.DisposeAsync();
			}
		}
	}

	private static async Task UpdateStageProgressionAsync(MySqlConnection connection, MySqlTransaction transaction, StageSettlementRequest request, byte bestRank)
	{
		MySqlCommand character = new MySqlCommand("UPDATE characterinfo SET exp=@exp,level=@level,levelpoint=@point WHERE id=@char", connection, transaction);
		try
		{
			character.Parameters.AddWithValue("@exp", request.After.Exp);
			character.Parameters.AddWithValue("@level", request.After.Level);
			character.Parameters.AddWithValue("@point", request.After.LevelPoint);
			character.Parameters.AddWithValue("@char", request.Identity.CharacterId);
			if (await character.ExecuteNonQueryAsync() != 1)
			{
				throw new InvalidOperationException("Personaje del stage no fue actualizado.");
			}
		}
		finally
		{
			if (character != null)
			{
				await character.DisposeAsync();
			}
		}
		character = new MySqlCommand("UPDATE usergameinfo SET gold=@gold WHERE id=@game", connection, transaction);
		try
		{
			character.Parameters.AddWithValue("@gold", request.GoldAfter);
			character.Parameters.AddWithValue("@game", request.Identity.GameInfoId);
			if (await character.ExecuteNonQueryAsync() != 1)
			{
				throw new InvalidOperationException("Saldo del stage no fue actualizada.");
			}
		}
		finally
		{
			if (character != null)
			{
				await character.DisposeAsync();
			}
		}
		if (bestRank == 0)
		{
			return;
		}
		MySqlCommand rank = new MySqlCommand("INSERT INTO userstageinfo(characterid,stage,`rank`,updatetime) VALUES(@char,@stage,@rank,NOW()) ON DUPLICATE KEY UPDATE `rank`=GREATEST(`rank`,VALUES(`rank`)),updatetime=NOW()", connection, transaction);
		try
		{
			rank.Parameters.AddWithValue("@char", request.Identity.CharacterId);
			rank.Parameters.AddWithValue("@stage", request.Identity.StageId);
			rank.Parameters.AddWithValue("@rank", bestRank);
			await rank.ExecuteNonQueryAsync();
		}
		finally
		{
			if (rank != null)
			{
				await rank.DisposeAsync();
			}
		}
	}

	private static async Task InsertStageCellLedgerAsync(MySqlConnection connection, MySqlTransaction transaction, StageSettlementRequest request)
	{
		for (int index = 0; index < request.Cells.Count; index++)
		{
			CellProgressionChange cell = request.Cells[index];
			MySqlCommand command = new MySqlCommand("INSERT INTO stage_result_cell_settlement_ledger (run_id,character_id,cell_index,slot_no,row_id,item_id,reported_exp,applied_exp,level_before,level_after,exp_before,exp_after) VALUES (@run,@char,@index,@slot,@row,@item,@reported,@applied,@level0,@level1,@exp0,@exp1)", connection, transaction);
			try
			{
				AddStageKey(command, request.Identity);
				AddStageCellParameters(command, index, cell);
				await command.ExecuteNonQueryAsync();
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
		}
	}

	private static async Task VerifyStageCellReplayAsync(MySqlConnection connection, MySqlTransaction transaction, StageSettlementRequest request)
	{
		MySqlCommand command = new MySqlCommand("SELECT cell_index,slot_no,row_id,item_id,reported_exp,applied_exp,level_before,level_after,exp_before,exp_after FROM stage_result_cell_settlement_ledger WHERE run_id=@run AND character_id=@char ORDER BY cell_index FOR UPDATE", connection, transaction);
		try
		{
			AddStageKey(command, request.Identity);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			try
			{
				int index = 0;
				while (await reader.ReadAsync())
				{
					if (index >= request.Cells.Count || !StageCellMatches(reader, request.Cells[index], index))
					{
						throw new InvalidOperationException("Replay de Cell EXP del stage diferente.");
					}
					index++;
				}
				if (index != request.Cells.Count)
				{
					throw new InvalidOperationException("Replay de Cell EXP del stage incompleto.");
				}
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private static bool StageCellMatches(DbDataReader reader, CellProgressionChange cell, int index)
	{
		if (reader.GetInt32(0) == index && reader.GetByte(1) == cell.Before.Slot && reader.GetInt32(2) == cell.Before.RowId && reader.GetInt32(3) == cell.Before.ItemId && Convert.ToUInt32(reader.GetValue(4)) == cell.ReportedExp && Convert.ToUInt32(reader.GetValue(5)) == cell.AppliedExp && reader.GetByte(6) == cell.Before.Level && reader.GetByte(7) == cell.After.Level && reader.GetInt64(8) == cell.Before.Exp)
		{
			return reader.GetInt64(9) == cell.After.Exp;
		}
		return false;
	}

	private static void AddStageCellParameters(MySqlCommand command, int index, CellProgressionChange cell)
	{
		command.Parameters.AddWithValue("@index", index);
		command.Parameters.AddWithValue("@slot", cell.Before.Slot);
		command.Parameters.AddWithValue("@row", cell.Before.RowId);
		command.Parameters.AddWithValue("@item", cell.Before.ItemId);
		command.Parameters.AddWithValue("@reported", cell.ReportedExp);
		command.Parameters.AddWithValue("@applied", cell.AppliedExp);
		command.Parameters.AddWithValue("@level0", cell.Before.Level);
		command.Parameters.AddWithValue("@level1", cell.After.Level);
		command.Parameters.AddWithValue("@exp0", cell.Before.Exp);
		command.Parameters.AddWithValue("@exp1", cell.After.Exp);
	}

	private static void AddStageParameters(MySqlCommand command, StageSettlementRequest request)
	{
		AddStageKey(command, request.Identity);
		command.Parameters.AddWithValue("@game", request.Identity.GameInfoId);
		command.Parameters.AddWithValue("@stage", request.Identity.StageId);
		command.Parameters.AddWithValue("@rank", request.Award.Rank);
		command.Parameters.AddWithValue("@reportedExp", request.Award.ReportedExp);
		command.Parameters.AddWithValue("@reportedGold", request.Award.ReportedGold);
		command.Parameters.AddWithValue("@metricA", request.Award.CellExpSlot1);
		command.Parameters.AddWithValue("@metricB", request.Award.CellExpSlot2);
		command.Parameters.AddWithValue("@metricC", request.Award.CellExpSlot3);
		command.Parameters.AddWithValue("@appliedExp", request.Award.AppliedExp);
		command.Parameters.AddWithValue("@appliedGold", request.Award.AppliedGold);
		command.Parameters.AddWithValue("@expAfter", request.After.Exp);
		command.Parameters.AddWithValue("@levelBefore", request.Before.Level);
		command.Parameters.AddWithValue("@levelAfter", request.After.Level);
		command.Parameters.AddWithValue("@pointAfter", request.After.LevelPoint);
		command.Parameters.AddWithValue("@goldAfter", request.GoldAfter);
	}

	private static void AddStageKey(MySqlCommand command, StageRunIdentity identity)
	{
		command.Parameters.AddWithValue("@run", identity.RunId.ToString("N"));
		command.Parameters.AddWithValue("@char", identity.CharacterId);
	}

	private static bool IsValidStageSettlement(StageSettlementRequest request)
	{
		if (request.Identity.RunId != Guid.Empty && request.Identity.CharacterId > 0 && request.Identity.GameInfoId > 0 && request.Identity.StageId > 0 && request.Award.Rank <= 5 && request.After.Exp >= request.Before.Exp && request.GoldAfter >= request.GoldBefore && request.GoldAfter <= int.MaxValue)
		{
			if (request.Cells.Count != 0)
			{
				if (request.Cells.Count == 3 && request.Cells.Select((CellProgressionChange cell) => cell.Before.Slot).Distinct().Count() == 3)
				{
					return request.Cells.All(IsValidStageCell);
				}
				return false;
			}
			return true;
		}
		return false;
	}

	private static bool IsValidStageCell(CellProgressionChange cell)
	{
		if (cell.After.Slot != cell.Before.Slot || cell.After.RowId != cell.Before.RowId || cell.After.ItemId != cell.Before.ItemId || cell.After.ItemHandle != cell.Before.ItemHandle || cell.Before.Exp < 0 || cell.After.Exp < 0 || cell.After.Level < cell.Before.Level || cell.AppliedExp > cell.ReportedExp)
		{
			return false;
		}
		if (cell.Before.RowId > 0)
		{
			int itemId = cell.Before.ItemId;
			if (itemId >= 8000 && itemId < 9000 && cell.ReportedExp != 0)
			{
				try
				{
					long num = checked(cell.Before.Exp + cell.AppliedExp);
					return cell.AppliedExp == cell.ReportedExp && ((cell.Before.Level < 99) ? (cell.After.Exp == num) : (cell.After.Exp <= num));
				}
				catch (OverflowException)
				{
					return false;
				}
			}
		}
		if (cell.AppliedExp == 0)
		{
			return cell.After == cell.Before;
		}
		return false;
	}

	private static StageSettlementResult FailedStageSettlement(CharacterProgressionState state)
	{
		return new StageSettlementResult(StageSettlementStatus.Failed, state.Level, state, 0u, 0);
	}

	private static Task EnsureStatBuffSpentSchemaAsync(MySqlConnection connection)
	{
		return Exec(connection, "CREATE TABLE IF NOT EXISTS characterstatbuff (characterid INT NOT NULL, stat VARCHAR(16) NOT NULL, amount SMALLINT UNSIGNED NOT NULL DEFAULT 0, PRIMARY KEY (characterid, stat)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4");
	}

	private static Task TrackStatBuffSpentAsync(MySqlConnection connection, MySqlTransaction transaction, int characterId, string column, int amount)
	{
		return ExecuteAsync(connection, transaction, "INSERT INTO characterstatbuff(characterid,stat,amount) VALUES(@char,@stat,@n) ON DUPLICATE KEY UPDATE amount=amount+VALUES(amount)", ("@char", characterId), ("@stat", column), ("@n", amount));
	}

	private static async Task RevertExpiredStatBuffsAsync(MySqlConnection connection, int userId)
	{
		_ = 4;
		try
		{
			MySqlTransaction transaction = await connection.BeginTransactionAsync();
			try
			{
				string text = string.Join(",", AllocatableStatColumns.Select((string column) => "SUM(IF(stat='" + column + "',amount,0)) AS " + column));
				string text2 = string.Join(",", AllocatableStatColumns.Select((string column) => $"c.{column}=GREATEST(0,CAST(c.{column} AS SIGNED)-b.{column})"));
				await ExecuteAsync(connection, transaction, "UPDATE characterinfo c JOIN (SELECT characterid," + text + " FROM characterstatbuff GROUP BY characterid) b ON b.characterid=c.id SET " + text2 + ",c.statbuff=0 WHERE c.userid=@u AND c.statbuffexpiry<=((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))", ("@u", userId));
				int rows = await ExecuteCountAsync(connection, transaction, "DELETE b FROM characterstatbuff b JOIN characterinfo c ON c.id=b.characterid WHERE c.userid=@u AND c.statbuffexpiry<=((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))", ("@u", userId));
				await transaction.CommitAsync();
				if (rows > 0)
				{
					Log.Ok("shop", "Stat Buff vencido: user={0}, {1} stat(s) revertidos", userId, rows);
				}
			}
			finally
			{
				if (transaction != null)
				{
					await transaction.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("shop", "RevertExpiredStatBuffsAsync(user={0}): {1}", userId, ex.Message);
		}
	}

	private static async Task<int> ReturnStatBuffSpentAsync(MySqlConnection connection, MySqlTransaction transaction, int characterId)
	{
		MySqlCommand command = new MySqlCommand("SELECT COALESCE(SUM(amount),0) FROM characterstatbuff WHERE characterid=@char FOR UPDATE", connection, transaction);
		int result;
		try
		{
			command.Parameters.AddWithValue("@char", characterId);
			int spent = Convert.ToInt32(await command.ExecuteScalarAsync());
			if (spent <= 0)
			{
				result = 0;
			}
			else
			{
				await ExecuteAsync(connection, transaction, "DELETE FROM characterstatbuff WHERE characterid=@char", ("@char", characterId));
				await ExecuteAsync(connection, transaction, "UPDATE characterinfo SET statbuff=statbuff+@n WHERE id=@char AND statbuffexpiry>((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))", ("@n", spent), ("@char", characterId));
				result = spent;
			}
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task EnsureStatExtensionSchemaAsync(MySqlConnection connection)
	{
		await Exec(connection, "ALTER TABLE characterinfo ADD COLUMN IF NOT EXISTS statextension INT UNSIGNED NOT NULL DEFAULT 0");
		MySqlCommand probe = new MySqlCommand("SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='characterinfo' AND COLUMN_NAME IN ('hit1','hit2','hit3','hit4','chit','hp','ap','attackspeed','speed','maxcp') AND COLUMN_TYPE NOT LIKE '%unsigned%'", connection);
		try
		{
			if (Convert.ToInt64(await probe.ExecuteScalarAsync()) != 0L)
			{
				string text = string.Join(",", Array.ConvertAll(AllocationStatColumns, (string column) => "MODIFY `" + column + "` TINYINT UNSIGNED NOT NULL DEFAULT 0"));
				await Exec(connection, "ALTER TABLE characterinfo " + text);
				Log.Ok("db", "characterinfo: atributos ampliados a TINYINT UNSIGNED (0..255)");
			}
		}
		finally
		{
			if (probe != null)
			{
				await probe.DisposeAsync();
			}
		}
	}

	public async Task<StatExtensionUseResult> UseStatExtensionAsync(int userId, int characterId, int storageRowId)
	{
		if (userId <= 0 || characterId <= 0 || storageRowId <= 0)
		{
			return new StatExtensionUseResult(StatExtensionUseStatus.Failed);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			StatExtensionUseResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				StatExtensionUseResult statExtensionUseResult;
				try
				{
					StoredItem item = await LoadStoredItemAsync(connection, transaction, userId, storageRowId, 10105);
					(long, long)? tuple = await LockStatExtensionAsync(connection, transaction, userId, characterId);
					if (!tuple.HasValue)
					{
						statExtensionUseResult = await RollbackStatExtensionAsync(transaction, StatExtensionUseStatus.CharacterMissing);
					}
					else if (item == null || InventoryTimeRules.IsExpired(item.LimitTime, tuple.Value.Item2))
					{
						statExtensionUseResult = await RollbackStatExtensionAsync(transaction, StatExtensionUseStatus.ItemMissing);
					}
					else
					{
						uint expiry = checked((uint)CharacterStatRules.ExtendStatExtension(tuple.Value.Item1, tuple.Value.Item2));
						await DeleteInventoryItemAsync(connection, transaction, item.Id, userId);
						if (await ExecuteCountAsync(connection, transaction, "UPDATE characterinfo SET statextension=@expiry WHERE id=@char AND userid=@u", ("@expiry", expiry), ("@char", characterId), ("@u", userId)) != 1)
						{
							throw new InvalidOperationException("Personaje cambió durante la transacción.");
						}
						await transaction.CommitAsync();
						Log.Ok("shop", "Stat extension usado: user={0} char={1} fila={2} vence={3}", userId, characterId, item.Id, expiry);
						statExtensionUseResult = new StatExtensionUseResult(StatExtensionUseStatus.Success, expiry);
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = statExtensionUseResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "UseStatExtensionAsync(user={0}, char={1}): {2}", userId, characterId, ex.Message);
			return new StatExtensionUseResult(StatExtensionUseStatus.Failed);
		}
	}

	private static async Task<(long Expiry, long Now)?> LockStatExtensionAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int characterId)
	{
		MySqlCommand command = new MySqlCommand("SELECT statextension,((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())) FROM characterinfo WHERE id=@char AND userid=@u AND auth<>10 FOR UPDATE", connection, transaction);
		(long Expiry, long Now)? result;
		try
		{
			command.Parameters.AddWithValue("@char", characterId);
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			(long Expiry, long Now)? tuple;
			try
			{
				tuple = ((await reader.ReadAsync()) ? new(long, long)?((Convert.ToInt64(reader.GetValue(0)), reader.GetInt64(1))) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = tuple;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<StatExtensionUseResult> RollbackStatExtensionAsync(MySqlTransaction transaction, StatExtensionUseStatus status)
	{
		await transaction.RollbackAsync();
		return new StatExtensionUseResult(status);
	}

	public async Task<StoragePurchaseResult> PurchaseStorageAsync(StoragePurchaseCommand request)
	{
		bool flag = request.UserId <= 0 || request.CharacterId <= 0 || request.CatalogItemId <= 0 || string.IsNullOrEmpty(request.AccountId) || request.BasePrice <= 0;
		if (!flag)
		{
			int storageCapacity = request.StorageCapacity;
			bool flag2 = ((storageCapacity < 1 || storageCapacity > 120) ? true : false);
			flag = flag2;
		}
		if (flag || request.Grants.Count == 0)
		{
			return new StoragePurchaseResult(StorageMutationStatus.Failed);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			StoragePurchaseResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				StoragePurchaseResult storagePurchaseResult;
				try
				{
					PaymentResolution payment = await ResolvePaymentAsync(connection, transaction, new PaymentQuoteRequest(request.UserId, request.Payment, request.BasePrice, !request.PayGold));
					if (payment.FailureStatus != 0)
					{
						storagePurchaseResult = new StoragePurchaseResult((StorageMutationStatus)payment.FailureStatus);
					}
					else
					{
						int balance = await LockWalletAsync(connection, transaction, request.UserId, request.AccountId, request.PayGold);
						int storageCapacity = ((!request.RealCashOnly) ? balance : (await LockedRealCashAsync(connection, transaction, request.AccountId)));
						storagePurchaseResult = ((storageCapacity >= payment.Cost) ? (await CommitStoragePurchaseAsync(connection, transaction, new StoragePurchaseState(request, payment, balance))) : new StoragePurchaseResult(StorageMutationStatus.InsufficientFunds, balance));
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = storagePurchaseResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "compra transacional user={0}: {1}", request.UserId, ex.Message);
			return new StoragePurchaseResult(StorageMutationStatus.Failed);
		}
	}

	private static async Task<StoragePurchaseResult> CommitStoragePurchaseAsync(MySqlConnection connection, MySqlTransaction transaction, StoragePurchaseState state)
	{
		StoragePurchaseCommand request = state.Request;
		if (!(await StorageCellsAvailableAsync(connection, transaction, request.UserId, request.StorageCapacity, request.Grants)))
		{
			return new StoragePurchaseResult(StorageMutationStatus.NoSpace, state.Balance);
		}
		int num = ((!(request.LimitedSale == null)) ? (await ClaimLimitedSaleUnitAsync(connection, transaction, request.LimitedSale)) : (-1));
		int remaining = num;
		if (request.LimitedSale != null && remaining < 0)
		{
			return new StoragePurchaseResult(StorageMutationStatus.LimitedSoldOut, state.Balance);
		}
		int[] rows = new int[request.Grants.Count];
		int newBalance = state.Balance - state.Payment.Cost;
		long? couponLogId = await ConsumeCouponAsync(connection, transaction, request.UserId, state.Payment, request.CatalogItemId);
		for (int i = 0; i < request.Grants.Count; i++)
		{
			StorageGrant grant = request.Grants[i];
			long ledgerId = await WriteEconomyLedgerAsync(connection, transaction, new EconomyLedgerEntry(request.UserId, request.CharacterId, grant.ItemId, (i == 0) ? state.Payment.Cost : 0, state.Balance, newBalance, !request.PayGold, EconomyLedgerKind.Purchase, 0, 0L, couponLogId?.ToString() ?? ""));
			int[] array = rows;
			int num2 = i;
			num = ((!(request.LimitedSale != null)) ? (await InsertPurchasedItemAsync(connection, transaction, request, grant, ledgerId)) : (await InsertLimitedSalePresentAsync(connection, transaction, request.UserId, grant.ItemId)));
			array[num2] = num;
		}
		if (!request.RealCashOnly)
		{
			await UpdateWalletAsync(connection, transaction, request.UserId, request.AccountId, request.PayGold, newBalance);
		}
		else
		{
			await UpdateRealCashAsync(connection, transaction, request.AccountId, newBalance);
		}
		int[] array2 = ((!request.PayGold) ? (await GrantRandomPresentAsync(connection, transaction, request.UserId, request.CharacterClass, state.Payment.Cost, request.Payment.UsesCoupon)) : Array.Empty<int>());
		int[] presents = array2;
		await transaction.CommitAsync();
		return new StoragePurchaseResult(StorageMutationStatus.Success, newBalance, request.Grants.ToArray(), rows, presents, state.Payment.CouponRowId, state.Payment.CouponItemId, state.Payment.LoggedDiscount, remaining);
	}

	private static async Task<int> InsertPurchasedItemAsync(MySqlConnection connection, MySqlTransaction transaction, StoragePurchaseCommand request, StorageGrant grant, long ledgerId)
	{
		int num = grant.Cell ?? (await FindFirstStorageSlotAsync(connection, transaction, request.UserId, request.StorageCapacity));
		int slot = num;
		int row = await InsertInventoryItemAsync(connection, transaction, request.UserId, grant.ItemId, slot, 0, grant.LimitTime, 0L, grant.PeriodStart);
		await SetPurchasedItemSerialAsync(connection, transaction, row, ledgerId, StorageEconomyRules.PurchaseSerialType(request.PayGold));
		return row;
	}

	public async Task<StorageSaleResult> SellStorageAsync(StorageSaleCommand request)
	{
		bool flag = request.UserId <= 0 || request.CharacterId <= 0 || (request.RowId <= 0 && !request.RemoveStack) || request.ItemId <= 0;
		if (!flag)
		{
			int cell = request.Cell;
			bool flag2 = ((cell < 0 || cell >= 120) ? true : false);
			flag = flag2;
		}
		if (flag || request.GoldCredit < 0)
		{
			return new StorageSaleResult(StorageMutationStatus.Failed, 0, 0, 0, 0, 0L);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			StorageSaleResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync();
				StorageSaleResult storageSaleResult2;
				try
				{
					MySqlCommand wallet = new MySqlCommand("SELECT gold FROM usergameinfo WHERE id=@u FOR UPDATE", connection, transaction);
					StorageSaleResult storageSaleResult;
					int previousGold;
					try
					{
						wallet.Parameters.AddWithValue("@u", request.UserId);
						object obj = await wallet.ExecuteScalarAsync();
						if (obj == null)
						{
							storageSaleResult = new StorageSaleResult(StorageMutationStatus.Failed, 0, 0, 0, 0, 0L);
							goto IL_03bd;
						}
						previousGold = Convert.ToInt32(obj);
					}
					finally
					{
						if (wallet != null)
						{
							await wallet.DisposeAsync();
						}
					}
					StorageSaleItem soldItem = await LockStorageSaleItemAsync(connection, transaction, request);
					if (soldItem == null)
					{
						storageSaleResult2 = new StorageSaleResult(StorageMutationStatus.Failed, 0, 0, 0, 0, 0L);
					}
					else
					{
						string commandText = (request.RemoveStack ? "DELETE FROM useriteminfo WHERE userid=@u AND characterid=0 AND itemid=@item AND slot=@cell" : "DELETE FROM useriteminfo WHERE id=@row AND userid=@u AND characterid=0 AND itemid=@item");
						wallet = new MySqlCommand(commandText, connection, transaction);
						int removed;
						try
						{
							wallet.Parameters.AddWithValue("@u", request.UserId);
							wallet.Parameters.AddWithValue("@item", request.ItemId);
							wallet.Parameters.AddWithValue("@cell", request.Cell);
							wallet.Parameters.AddWithValue("@row", request.RowId);
							removed = await wallet.ExecuteNonQueryAsync();
						}
						finally
						{
							if (wallet != null)
							{
								await wallet.DisposeAsync();
							}
						}
						if (removed == 0)
						{
							storageSaleResult2 = new StorageSaleResult(StorageMutationStatus.Failed, 0, 0, 0, 0, 0L);
						}
						else
						{
							wallet = new MySqlCommand("UPDATE usergameinfo SET gold=gold+@gold WHERE id=@u", connection, transaction);
							try
							{
								wallet.Parameters.AddWithValue("@gold", request.GoldCredit);
								wallet.Parameters.AddWithValue("@u", request.UserId);
								await wallet.ExecuteNonQueryAsync();
							}
							finally
							{
								if (wallet != null)
								{
									await wallet.DisposeAsync();
								}
							}
							int gold = checked(previousGold + request.GoldCredit);
							await WriteEconomyLedgerAsync(connection, transaction, new EconomyLedgerEntry(request.UserId, request.CharacterId, request.ItemId, request.GoldCredit, previousGold, gold, Cash: false, EconomyLedgerKind.Sale, soldItem.Level, soldItem.Experience));
							await transaction.CommitAsync();
							storageSaleResult2 = new StorageSaleResult(StorageMutationStatus.Success, gold, request.GoldCredit, request.RowId, (byte)Math.Clamp(soldItem.Level, 0, 255), soldItem.Experience);
						}
					}
					goto end_IL_0228;
					IL_03bd:
					storageSaleResult2 = storageSaleResult;
					end_IL_0228:;
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = storageSaleResult2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "venda transacional user={0} row={1}: {2}", request.UserId, request.RowId, ex.Message);
			return new StorageSaleResult(StorageMutationStatus.Failed, 0, 0, 0, 0, 0L);
		}
	}

	private static async Task<int> LockWalletAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, string accountId, bool gold)
	{
		if (!gold)
		{
			MySqlCommand seed = new MySqlCommand("INSERT IGNORE INTO cash(id,cash) VALUES(@account,0)", connection, transaction);
			try
			{
				seed.Parameters.AddWithValue("@account", accountId);
				await seed.ExecuteNonQueryAsync();
			}
			finally
			{
				if (seed != null)
				{
					await seed.DisposeAsync();
				}
			}
		}
		string commandText = (gold ? "SELECT gold FROM usergameinfo WHERE id=@id FOR UPDATE" : "SELECT cash+rcash FROM cash WHERE id=@account FOR UPDATE");
		MySqlCommand command = new MySqlCommand(commandText, connection, transaction);
		int result;
		try
		{
			command.Parameters.AddWithValue("@id", userId);
			command.Parameters.AddWithValue("@account", accountId);
			object obj = await command.ExecuteScalarAsync();
			result = ((obj == null) ? (-1) : Convert.ToInt32(obj));
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task<StorageSaleItem?> LockStorageSaleItemAsync(MySqlConnection connection, MySqlTransaction transaction, StorageSaleCommand request)
	{
		string text = (request.RemoveStack ? "slot=@cell AND userid=@u AND characterid=0 AND itemid=@item" : "id=@row AND userid=@u AND characterid=0 AND itemid=@item");
		MySqlCommand command = new MySqlCommand("SELECT level,exp FROM useriteminfo WHERE " + text + " LIMIT 1 FOR UPDATE", connection, transaction);
		StorageSaleItem result;
		try
		{
			command.Parameters.AddWithValue("@row", request.RowId);
			command.Parameters.AddWithValue("@cell", request.Cell);
			command.Parameters.AddWithValue("@u", request.UserId);
			command.Parameters.AddWithValue("@item", request.ItemId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			StorageSaleItem storageSaleItem;
			try
			{
				storageSaleItem = ((await reader.ReadAsync()) ? new StorageSaleItem(reader.GetInt32(0), reader.GetInt64(1)) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = storageSaleItem;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static async Task UpdateWalletAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, string accountId, bool gold, int balance)
	{
		if (!gold)
		{
			MySqlCommand seed = new MySqlCommand("INSERT IGNORE INTO cash(id,cash) VALUES(@account,0)", connection, transaction);
			try
			{
				seed.Parameters.AddWithValue("@account", accountId);
				await seed.ExecuteNonQueryAsync();
			}
			finally
			{
				if (seed != null)
				{
					await seed.DisposeAsync();
				}
			}
		}
		string commandText = (gold ? "UPDATE usergameinfo SET gold=@balance WHERE id=@id" : SpendableCashUpdateSql("@balance"));
		MySqlCommand command = new MySqlCommand(commandText, connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@balance", balance);
			command.Parameters.AddWithValue("@id", userId);
			command.Parameters.AddWithValue("@account", accountId);
			if (await command.ExecuteNonQueryAsync() != 1)
			{
				throw new InvalidOperationException("Carteira mudou durante a compra.");
			}
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private static async Task SetPurchasedItemSerialAsync(MySqlConnection connection, MySqlTransaction transaction, int rowId, long ledgerId, byte serialType)
	{
		if (ledgerId <= 0)
		{
			throw new InvalidOperationException("Ledger sin identidade para el serial del objeto.");
		}
		MySqlCommand command = new MySqlCommand("UPDATE useriteminfo SET item_sn=@serial,sn_type=@type WHERE id=@id", connection, transaction);
		try
		{
			command.Parameters.AddWithValue("@serial", ledgerId);
			command.Parameters.AddWithValue("@type", serialType);
			command.Parameters.AddWithValue("@id", rowId);
			if (await command.ExecuteNonQueryAsync() != 1)
			{
				throw new InvalidOperationException("Error al vincular objeto al ledger de la compra.");
			}
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
	}

	private static async Task<bool> StorageCellsAvailableAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int storageCapacity, IReadOnlyList<StorageGrant> grants)
	{
		foreach (StorageGrant grant in grants)
		{
			if (!grant.Cell.HasValue)
			{
				continue;
			}
			if (grant.Cell < 0 || grant.Cell >= storageCapacity)
			{
				return false;
			}
			MySqlCommand command = new MySqlCommand("SELECT itemid FROM useriteminfo WHERE userid=@u AND characterid=0 AND slot=@cell FOR UPDATE", connection, transaction);
			try
			{
				command.Parameters.AddWithValue("@u", userId);
				command.Parameters.AddWithValue("@cell", grant.Cell.Value);
				MySqlDataReader reader = await command.ExecuteReaderAsync();
				bool result;
				try
				{
					while (await reader.ReadAsync())
					{
						bool flag = reader.GetInt32(0) != grant.ItemId;
						if (!flag)
						{
							int itemId = grant.ItemId;
							bool flag2 = ((itemId < 12000 || itemId > 12999) ? true : false);
							flag = flag2;
						}
						if (!flag)
						{
							continue;
						}
						result = false;
						goto IL_033a;
					}
				}
				finally
				{
					if (reader != null)
					{
						await reader.DisposeAsync();
					}
				}
				goto end_IL_00e9;
				IL_033a:
				return result;
				end_IL_00e9:;
			}
			finally
			{
				if (command != null)
				{
					await command.DisposeAsync();
				}
			}
		}
		return true;
	}

	private static async Task<int> FindFirstStorageSlotAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int storageCapacity)
	{
		bool[] occupied = new bool[storageCapacity];
		MySqlCommand command = new MySqlCommand("SELECT slot FROM useriteminfo WHERE userid=@u AND characterid=0 FOR UPDATE", connection, transaction);
		int result;
		try
		{
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			int num2;
			try
			{
				while (await reader.ReadAsync())
				{
					int @int = reader.GetInt32(0);
					if (@int >= 0 && @int < storageCapacity)
					{
						occupied[@int] = true;
					}
				}
				int num = Array.FindIndex(occupied, (bool value) => !value);
				if (num < 0)
				{
					throw new InvalidOperationException("Storage sin casilla libre.");
				}
				num2 = num;
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = num2;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	public async Task<bool?> ConsumeStorageUnitAsync(int userId, int storageRowId, int itemId)
	{
		if (userId <= 0 || storageRowId <= 0 || itemId <= 0)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool? result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool? flag;
				try
				{
					StoredItem item = await LoadStoredItemAsync(connection, transaction, userId, storageRowId, itemId);
					MySqlCommand clock = new MySqlCommand("SELECT ((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW()))", connection, transaction);
					long now;
					try
					{
						now = Convert.ToInt64(await clock.ExecuteScalarAsync());
					}
					finally
					{
						if (clock != null)
						{
							await clock.DisposeAsync();
						}
					}
					if (item == null || InventoryTimeRules.IsExpired(item.LimitTime, now))
					{
						await transaction.RollbackAsync();
						flag = false;
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, item.Id, userId);
						await transaction.CommitAsync();
						flag = true;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "ConsumeStorageUnitAsync(user={0}, fila={1}, item={2}): {3}", userId, storageRowId, itemId, ex.Message);
			return null;
		}
	}

	private static async Task EnsureTimedEffectSchemaAsync(MySqlConnection connection)
	{
		string text = string.Join(",", TimedEffectRules.All.Select((TimedEffect effect) => "ADD COLUMN IF NOT EXISTS " + TimedEffectRules.Column(effect) + " INT UNSIGNED NOT NULL DEFAULT 0"));
		await Exec(connection, "ALTER TABLE characterinfo " + text);
		await Exec(connection, "ALTER TABLE usergameinfo ADD COLUMN IF NOT EXISTS eventticket INT NOT NULL DEFAULT 0");
		await Exec(connection, "ALTER TABLE usergameinfo ADD COLUMN IF NOT EXISTS freeticket INT NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS freeticketday INT NOT NULL DEFAULT 0");
		await Exec(connection, "ALTER TABLE usergameinfo ADD COLUMN IF NOT EXISTS eventpoint INT NOT NULL DEFAULT 0");
		await Exec(connection, "ALTER TABLE usergameinfo ADD COLUMN IF NOT EXISTS eventletters INT UNSIGNED NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS eventword0 SMALLINT UNSIGNED NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS eventword1 SMALLINT UNSIGNED NOT NULL DEFAULT 0,ADD COLUMN IF NOT EXISTS eventword2 SMALLINT UNSIGNED NOT NULL DEFAULT 0");
		await Exec(connection, "ALTER TABLE usergameinfo ADD COLUMN IF NOT EXISTS enchant20 INT UNSIGNED NOT NULL DEFAULT 0");
		await Exec(connection, "ALTER TABLE characterinfo ADD COLUMN IF NOT EXISTS advance TINYINT UNSIGNED NOT NULL DEFAULT 0");
	}

	private static TimedEffects MapTimedEffects(DbDataReader r, int first)
	{
		DbDataReader r2 = r;
		return new TimedEffects(At(0), At(1), At(2), At(3), At(4), At(5));
		uint At(int i)
		{
			return checked((uint)Convert.ToInt64(r2.GetValue(first + i)));
		}
	}

	public async Task<ConsumeResult> UseTimedEffectAsync(int userId, int characterId, StorageItem item, TimedEffectProduct product)
	{
		if (userId <= 0 || characterId <= 0 || item.Id <= 0)
		{
			return default(ConsumeResult);
		}
		string column = TimedEffectRules.Column(product.Effect);
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ConsumeResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				ConsumeResult consumeResult;
				try
				{
					(long Current, long Now)? character = await LockCharacterColumnAsync(connection, transaction, userId, characterId, column);
					bool flag = !character.HasValue;
					if (!flag)
					{
						flag = !(await AllLiveAsync(connection, transaction, userId, item));
					}
					if (flag)
					{
						await transaction.RollbackAsync();
						consumeResult = default(ConsumeResult);
					}
					else
					{
						uint expiry = checked((uint)TimedEffectRules.Extend(character.Value.Current, character.Value.Now, product.Minutes));
						await DeleteInventoryItemAsync(connection, transaction, item.Id, userId);
						if (await ExecuteCountAsync(connection, transaction, "UPDATE characterinfo SET " + column + "=@expiry WHERE id=@char AND userid=@u", ("@expiry", expiry), ("@char", characterId), ("@u", userId)) != 1)
						{
							throw new InvalidOperationException("Personaje cambió durante la transacción.");
						}
						await transaction.CommitAsync();
						Log.Ok("shop", "efecto {0} usado: user={1} char={2} fila={3} vence={4}", product.Effect, userId, characterId, item.Id, expiry);
						consumeResult = new ConsumeResult(Success: true, expiry);
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = consumeResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "UseTimedEffectAsync(user={0}, char={1}, {2}): {3}", userId, characterId, product.Effect, ex.Message);
			return default(ConsumeResult);
		}
	}

	private static async Task<(long Current, long Now)?> LockCharacterColumnAsync(MySqlConnection connection, MySqlTransaction transaction, int userId, int characterId, string column)
	{
		MySqlCommand command = new MySqlCommand("SELECT " + column + ",((TO_DAYS(NOW())*24+HOUR(NOW()))*60+MINUTE(NOW())) FROM characterinfo WHERE id=@char AND userid=@u AND auth<>10 FOR UPDATE", connection, transaction);
		(long Current, long Now)? result;
		try
		{
			command.Parameters.AddWithValue("@char", characterId);
			command.Parameters.AddWithValue("@u", userId);
			MySqlDataReader reader = await command.ExecuteReaderAsync();
			(long Current, long Now)? tuple;
			try
			{
				tuple = ((await reader.ReadAsync()) ? new(long, long)?((Convert.ToInt64(reader.GetValue(0)), reader.GetInt64(1))) : null);
			}
			finally
			{
				if (reader != null)
				{
					await reader.DisposeAsync();
				}
			}
			result = tuple;
		}
		finally
		{
			if (command != null)
			{
				await command.DisposeAsync();
			}
		}
		return result;
	}

	private static Task<int> RefillFreeTicketsAsync(MySqlConnection connection, MySqlTransaction? transaction, int userId, int day)
	{
		return ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET freeticket=@n, freeticketday=@d WHERE id=@u AND freeticketday<>@d", ("@n", 3), ("@d", day), ("@u", userId));
	}

	public async Task<TicketBalance> LoadTicketsAsync(int userId, int day)
	{
		_ = 6;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			TicketBalance result;
			try
			{
				await connection.OpenAsync();
				await RefillFreeTicketsAsync(connection, null, userId, day);
				MySqlCommand command = new MySqlCommand("SELECT freeticket,eventticket FROM usergameinfo WHERE id=@u", connection);
				TicketBalance ticketBalance2;
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					TicketBalance ticketBalance;
					try
					{
						ticketBalance = ((await reader.ReadAsync()) ? new TicketBalance((uint)Math.Max(0, reader.GetInt32(0)), (uint)Math.Max(0, reader.GetInt32(1))) : default(TicketBalance));
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
					ticketBalance2 = ticketBalance;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = ticketBalance2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "LoadTicketsAsync({0}): {1}", userId, ex.Message);
			return default(TicketBalance);
		}
	}

	public async Task<bool[]?> TakeTicketsAsync(IReadOnlyList<int> userIds, int day)
	{
		_ = 8;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool[] result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool[] array;
				try
				{
					bool[] fromFree = new bool[userIds.Count];
					int index = 0;
					while (true)
					{
						if (index < userIds.Count)
						{
							int userId = userIds[index];
							await RefillFreeTicketsAsync(connection, transaction, userId, day);
							if (await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET freeticket=freeticket-1 WHERE id=@u AND freeticket>0", ("@u", userId)) == 1)
							{
								fromFree[index] = true;
							}
							else if (await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET eventticket=eventticket-1 WHERE id=@u AND eventticket>0", ("@u", userId)) != 1)
							{
								await transaction.RollbackAsync();
								array = null;
								break;
							}
							index++;
							continue;
						}
						await transaction.CommitAsync();
						array = fromFree;
						break;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = array;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("stage", "TakeTicketsAsync: {0}", ex.Message);
			return null;
		}
	}

	public async Task GiveBackTicketsAsync(IReadOnlyList<int> userIds, bool[] fromFree)
	{
		_ = 5;
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync();
				try
				{
					for (int index = 0; index < userIds.Count; index++)
					{
						await ExecuteCountAsync(connection, transaction, fromFree[index] ? "UPDATE usergameinfo SET freeticket=freeticket+1 WHERE id=@u" : "UPDATE usergameinfo SET eventticket=eventticket+1 WHERE id=@u", ("@u", userIds[index]));
					}
					await transaction.CommitAsync();
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
		}
		catch (Exception ex)
		{
			Log.Error("stage", "GiveBackTicketsAsync: {0}", ex.Message);
		}
	}

	public async Task<ConsumeResult> RedeemEventTicketAsync(int userId, StorageItem ticket, int amount)
	{
		if (userId <= 0 || ticket.Id <= 0 || amount <= 0)
		{
			return default(ConsumeResult);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ConsumeResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				ConsumeResult consumeResult;
				try
				{
					if (!(await AllLiveAsync(connection, transaction, userId, ticket)))
					{
						await transaction.RollbackAsync();
						consumeResult = default(ConsumeResult);
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, ticket.Id, userId);
						await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET eventticket=eventticket+@n WHERE id=@u", ("@n", amount), ("@u", userId));
						MySqlCommand total = new MySqlCommand("SELECT eventticket FROM usergameinfo WHERE id=@u", connection, transaction);
						ConsumeResult consumeResult2;
						try
						{
							total.Parameters.AddWithValue("@u", userId);
							uint tickets = checked((uint)Convert.ToInt32(await total.ExecuteScalarAsync()));
							await transaction.CommitAsync();
							Log.Ok("shop", "Event Ticket: user={0} fila={1} +{2} -> {3}", userId, ticket.Id, amount, tickets);
							consumeResult2 = new ConsumeResult(Success: true, tickets);
						}
						finally
						{
							if (total != null)
							{
								await total.DisposeAsync();
							}
						}
						consumeResult = consumeResult2;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = consumeResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "RedeemEventTicketAsync(user={0}, fila={1}): {2}", userId, ticket.Id, ex.Message);
			return default(ConsumeResult);
		}
	}

	public async Task<bool> UseExpBagAsync(int userId, int characterId, StorageItem bag, CharacterProgressionState before, CharacterProgressionState after)
	{
		if (userId <= 0 || characterId <= 0 || bag.Id <= 0)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				bool flag;
				try
				{
					if (!(await AllLiveAsync(connection, transaction, userId, bag)))
					{
						await transaction.RollbackAsync();
						flag = false;
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, bag.Id, userId);
						if (await ExecuteCountAsync(connection, transaction, "UPDATE characterinfo SET exp=@exp,level=@level,levelpoint=@points WHERE id=@char AND userid=@u AND exp=@before AND level=@beforeLevel", ("@exp", after.Exp), ("@level", after.Level), ("@points", after.LevelPoint), ("@char", characterId), ("@u", userId), ("@before", before.Exp), ("@beforeLevel", before.Level)) != 1)
						{
							throw new InvalidOperationException("Personaje cambió durante la transacción.");
						}
						await transaction.CommitAsync();
						Log.Ok("level", "bolsa de EXP: user={0} char={1} fila={2} exp {3}->{4} nivel {5}->{6}", userId, characterId, bag.Id, before.Exp, after.Exp, before.Level, after.Level);
						flag = true;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("level", "UseExpBagAsync(user={0}, char={1}): {2}", userId, characterId, ex.Message);
			return false;
		}
	}

	private static async Task EnsureTutorialQuestOfferSchemaAsync(MySqlConnection connection)
	{
		MySqlCommand exists = new MySqlCommand("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='usergameinfo' AND column_name='questoffer'", connection);
		try
		{
			if (Convert.ToInt64(await exists.ExecuteScalarAsync()) <= 0)
			{
				await Exec(connection, "ALTER TABLE usergameinfo ADD COLUMN questoffer TINYINT NOT NULL DEFAULT 0");
				await Exec(connection, "UPDATE usergameinfo SET questoffer=1");
			}
		}
		finally
		{
			if (exists != null)
			{
				await exists.DisposeAsync();
			}
		}
	}

	public async Task<bool> TakeTutorialQuestOfferAsync(int userId)
	{
		if (userId <= 0)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				MySqlCommand command = new MySqlCommand("UPDATE usergameinfo SET questoffer=1 WHERE id=@u AND questoffer=0", connection);
				bool flag;
				try
				{
					command.Parameters.AddWithValue("@u", userId);
					flag = await command.ExecuteNonQueryAsync() == 1;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("login", "TakeTutorialQuestOfferAsync(user={0}): {1}", userId, ex.Message);
			return false;
		}
	}

	private static Task EnsureStatBuffSchemaAsync(MySqlConnection connection)
	{
		return Exec(connection, "ALTER TABLE characterinfo ADD COLUMN IF NOT EXISTS statbuff SMALLINT UNSIGNED NOT NULL DEFAULT 0, ADD COLUMN IF NOT EXISTS statbuffexpiry INT UNSIGNED NOT NULL DEFAULT 0");
	}

	public async Task<(StatBuffOutcome Outcome, StatBuffState State)> UseStatBuffAsync(int userId, int characterId, StorageItem item, StatBuffProduct product)
	{
		if (userId <= 0 || characterId <= 0 || item.Id <= 0)
		{
			return (Outcome: StatBuffOutcome.Failed, State: default(StatBuffState));
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			(StatBuffOutcome Failed, StatBuffState) result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				(StatBuffOutcome Failed, StatBuffState) tuple;
				try
				{
					(long Current, long Now)? character = await LockCharacterColumnAsync(connection, transaction, userId, characterId, "statbuffexpiry");
					bool flag = !character.HasValue;
					if (!flag)
					{
						flag = !(await AllLiveAsync(connection, transaction, userId, item));
					}
					if (flag)
					{
						await transaction.RollbackAsync();
						tuple = (Failed: StatBuffOutcome.Failed, default(StatBuffState));
					}
					else if (StatBuffRules.IsActive((uint)character.Value.Current, character.Value.Now))
					{
						await transaction.RollbackAsync();
						tuple = (Failed: StatBuffOutcome.AlreadyActive, default(StatBuffState));
					}
					else
					{
						uint expiry = checked((uint)(character.Value.Now + product.Minutes));
						await DeleteInventoryItemAsync(connection, transaction, item.Id, userId);
						if (await ExecuteCountAsync(connection, transaction, "UPDATE characterinfo SET statbuff=@stats,statbuffexpiry=@expiry WHERE id=@char AND userid=@u", ("@stats", product.Stats), ("@expiry", expiry), ("@char", characterId), ("@u", userId)) != 1)
						{
							throw new InvalidOperationException("Personaje cambió durante la transacción.");
						}
						await transaction.CommitAsync();
						Log.Ok("shop", "Stat Buff: user={0} char={1} fila={2} +{3} vence={4}", userId, characterId, item.Id, product.Stats, expiry);
						tuple = (Failed: StatBuffOutcome.Applied, new StatBuffState(product.Stats, expiry));
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = tuple;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "UseStatBuffAsync(user={0}, char={1}): {2}", userId, characterId, ex.Message);
			return (Outcome: StatBuffOutcome.Failed, State: default(StatBuffState));
		}
	}

	public async Task<ConsumeResult> UsePuStatAsync(int userId, StorageItem item, int points)
	{
		if (userId <= 0 || item.Id <= 0 || points <= 0)
		{
			return default(ConsumeResult);
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ConsumeResult result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				ConsumeResult consumeResult;
				try
				{
					if (!(await AllLiveAsync(connection, transaction, userId, item)))
					{
						await transaction.RollbackAsync();
						consumeResult = default(ConsumeResult);
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, item.Id, userId);
						if (await ExecuteCountAsync(connection, transaction, "UPDATE usergameinfo SET powerlevelpoint=powerlevelpoint+@n WHERE id=@u", ("@n", points), ("@u", userId)) != 1)
						{
							throw new InvalidOperationException("Cuenta cambió durante la transacción.");
						}
						MySqlCommand total = new MySqlCommand("SELECT powerlevelpoint FROM usergameinfo WHERE id=@u", connection, transaction);
						ConsumeResult consumeResult2;
						try
						{
							total.Parameters.AddWithValue("@u", userId);
							uint newTotal = checked((uint)Convert.ToInt32(await total.ExecuteScalarAsync()));
							await transaction.CommitAsync();
							Log.Ok("shop", "PU Stat: user={0} fila={1} +{2} -> {3}", userId, item.Id, points, newTotal);
							consumeResult2 = new ConsumeResult(Success: true, newTotal);
						}
						finally
						{
							if (total != null)
							{
								await total.DisposeAsync();
							}
						}
						consumeResult = consumeResult2;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = consumeResult;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "UsePuStatAsync(user={0}, fila={1}): {2}", userId, item.Id, ex.Message);
			return default(ConsumeResult);
		}
	}

	public async Task<PostMarkOutcome> RemovePostMarkAsync(int userId, StorageItem remover, StorageItem target)
	{
		if (userId <= 0 || remover.Id <= 0 || target.Id <= 0 || remover.Id == target.Id)
		{
			return PostMarkOutcome.Failed;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			PostMarkOutcome result;
			try
			{
				await connection.OpenAsync();
				MySqlTransaction transaction = await connection.BeginTransactionAsync(IsolationLevel.Serializable);
				PostMarkOutcome postMarkOutcome;
				try
				{
					if (!(await AllLiveAsync(connection, transaction, userId, remover, target)))
					{
						await transaction.RollbackAsync();
						postMarkOutcome = PostMarkOutcome.Failed;
					}
					else if (await ExecuteCountAsync(connection, transaction, "UPDATE useriteminfo SET postmark=0 WHERE id=@row AND userid=@u AND postmark<>0", ("@row", target.Id), ("@u", userId)) != 1)
					{
						await transaction.RollbackAsync();
						postMarkOutcome = PostMarkOutcome.NotPosted;
					}
					else
					{
						await DeleteInventoryItemAsync(connection, transaction, remover.Id, userId);
						await transaction.CommitAsync();
						Log.Ok("shop", "Remove Post Mark: user={0} removedor={1} objeto={2}", userId, remover.Id, target.Id);
						postMarkOutcome = PostMarkOutcome.Removed;
					}
				}
				finally
				{
					if (transaction != null)
					{
						await transaction.DisposeAsync();
					}
				}
				result = postMarkOutcome;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("shop", "RemovePostMarkAsync(user={0}, objeto={1}): {2}", userId, target.Id, ex.Message);
			return PostMarkOutcome.Failed;
		}
	}

	private static Task EnsureZombieRecordSchemaAsync(MySqlConnection connection)
	{
		return Exec(connection, "CREATE TABLE IF NOT EXISTS zombie_record_v925 (characterid INT NOT NULL PRIMARY KEY, survivor_win INT NOT NULL DEFAULT 0, zombie_win INT NOT NULL DEFAULT 0, lose INT NOT NULL DEFAULT 0, points INT NOT NULL DEFAULT 0, KEY ix_points (points)) ENGINE=InnoDB");
	}

	public static int ZombieRoundPoints(ZombieRoundOutcome outcome)
	{
		return (outcome.Won ? 2 : 0) + outcome.Infections;
	}

	public async Task<bool> AddZombieRoundAsync(ZombieRoundOutcome outcome)
	{
		if (outcome.CharacterId <= 0)
		{
			return false;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			bool result;
			try
			{
				await connection.OpenAsync();
				await EnsureZombieRecordSchemaAsync(connection);
				MySqlCommand command = new MySqlCommand("INSERT INTO zombie_record_v925(characterid,survivor_win,zombie_win,lose,points) VALUES(@c,@s,@z,@l,@p) ON DUPLICATE KEY UPDATE survivor_win=survivor_win+VALUES(survivor_win),zombie_win=zombie_win+VALUES(zombie_win),lose=lose+VALUES(lose),points=points+VALUES(points)", connection);
				bool flag;
				try
				{
					command.Parameters.AddWithValue("@c", outcome.CharacterId);
					command.Parameters.AddWithValue("@s", (outcome.Won && !outcome.AsZombie) ? 1 : 0);
					command.Parameters.AddWithValue("@z", (outcome.Won && outcome.AsZombie) ? 1 : 0);
					command.Parameters.AddWithValue("@l", (!outcome.Won) ? 1 : 0);
					command.Parameters.AddWithValue("@p", ZombieRoundPoints(outcome));
					await command.ExecuteNonQueryAsync();
					flag = true;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = flag;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("zombie", "AddZombieRoundAsync(char={0}): {1}", outcome.CharacterId, ex.Message);
			return false;
		}
	}

	public async Task<ZombieRecord925> LoadZombieRecordAsync(int characterId)
	{
		if (characterId <= 0)
		{
			return ZombieRecord925.Empty;
		}
		try
		{
			MySqlConnection connection = new MySqlConnection(_conn);
			ZombieRecord925 result;
			try
			{
				await connection.OpenAsync();
				await EnsureZombieRecordSchemaAsync(connection);
				MySqlCommand command = new MySqlCommand("SELECT z.survivor_win, z.zombie_win, z.lose, z.points, (SELECT COUNT(*) FROM zombie_record_v925 o WHERE o.points > z.points) + 1 FROM zombie_record_v925 z WHERE z.characterid=@c", connection);
				ZombieRecord925 zombieRecord2;
				try
				{
					command.Parameters.AddWithValue("@c", characterId);
					MySqlDataReader reader = await command.ExecuteReaderAsync();
					ZombieRecord925 zombieRecord;
					try
					{
						zombieRecord = ((await reader.ReadAsync()) ? new ZombieRecord925(Convert.ToInt32(reader.GetValue(4)), reader.GetInt32(3), reader.GetInt32(0), reader.GetInt32(1), reader.GetInt32(2)) : ZombieRecord925.Empty);
					}
					finally
					{
						if (reader != null)
						{
							await reader.DisposeAsync();
						}
					}
					zombieRecord2 = zombieRecord;
				}
				finally
				{
					if (command != null)
					{
						await command.DisposeAsync();
					}
				}
				result = zombieRecord2;
			}
			finally
			{
				if (connection != null)
				{
					await connection.DisposeAsync();
				}
			}
			return result;
		}
		catch (Exception ex)
		{
			Log.Error("zombie", "LoadZombieRecordAsync(char={0}): {1}", characterId, ex.Message);
			return ZombieRecord925.Empty;
		}
	}
}
