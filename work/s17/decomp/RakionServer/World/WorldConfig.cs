using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Threading;
using RakionServer.Common;
using RakionServer.World.CharSelect;
using RakionServer.World.Domain;

namespace RakionServer.World;

public sealed class WorldConfig
{
	public sealed class GameplayClockConfig
	{
		public GameplayTickMode TickMode;

		public int TickIntervalMs = 150;

		public int StatusBeatMs = 1000;
	}

	public sealed class ChatConfig
	{
		public bool Enabled;

		public string AbuseFile = "abusestring.txt";

		public int Burst = 5;

		public int WindowSeconds = 5;

		public int RepeatLimit = 3;

		public int RepeatWindowSeconds = 10;

		public int AutoMuteSeconds = 30;
	}

	public sealed class LadderConfig
	{
		public int Port;

		public byte[] Maps = new byte[2] { 171, 172 };

		public byte Mode = 3;

		public byte Rounds = 1;

		public byte Kills = 5;

		public ushort DurationSeconds = 432;
	}

	public sealed class ClanConfig
	{
		public bool Enabled;

		public int MaxMembers = 99;

		public int TreeMaxChildren = 7;

		public int WarWinExp = 30;

		public int WarDrawExp = 10;

		public int WarLoseExp;
	}

	public sealed class DualistConfig
	{
		public int RequiredLevel;

		public string Notice = "Debes tener al menos 1 o mas personajes Lv {0} para crear Dualist";
	}

	public sealed class GachaConfig
	{
		public int DrawCash = 1500;

		public int RedrawCash = 2000;

		public int PreviewGold = 3000;
	}

	public sealed class CharacterDeleteConfig
	{
		public bool Enabled;

		public string Sender = "administrator@localhost";

		public string Subject = "Rakion";

		public string BodyFileName = "deletion.txt";

		public string PickupFolder = "";

		public string BaseDirectory = Environment.CurrentDirectory;
	}

	public sealed class BotEngineConfig
	{
		public bool Enabled;

		public string HostPath = "BotEngineHost.exe";

		public string ClientRoot = ".";

		public int StartupTimeoutSeconds = 30;

		public int ShutdownTimeoutSeconds = 5;

		public int MaxBotsPerField = 4;

		public bool Pruebas925;
	}

	public sealed class DbConfig
	{
		public string Ip = "localhost";

		public int Port = 3306;

		public string User = "root";

		public string Pass = "123456";

		public string Name = "rakion";

		public string ConnectionString => $"Server={Ip};Port={Port};Database={Name};Uid={User};Pwd={Pass};" + "Pooling=true;Default Command Timeout=15;Connection Timeout=10;AllowPublicKeyRetrieval=true;SslMode=None;TreatTinyAsBoolean=false";
	}

	public int ServerId = 1;

	public int MaxUser = 500;

	public int StageBossBoxChancePercent = 40;

	public int MaxField = 2000;

	public int Port = 40708;

	public IPAddress ListenAddress = IPAddress.Loopback;

	public int UdpPort1 = 40708;

	public int UdpPort2 = 40709;

	public bool UdpRelayCompatibilityEnabled = true;

	public bool ForceTunneling;

	public int UdpRelayPacketsPerSecond = 300;

	public int UdpRelayBurst = 600;

	public bool UdpNativeRelayEnabled = true;

	public IPAddress? UdpPublicAddress;

	public string BrokerIp = "127.0.0.1";

	public int BrokerPort = 40706;

	public string BrokerCode = "";

	public BuddyEndpoint Buddy = new BuddyEndpoint("127.0.0.1", 8600);

	public int AuthType;

	public string AuthHost = "127.0.0.1";

	public int AuthPort = 80;

	public string AuthPage = "/auth.asp";

	public bool AllowPasswordLogin = true;

	public bool ClientHashEnforced;

	private ClientHashSettings _clientHashes = new ClientHashSettings(Enforced: false, "", "");

	public int RequiredClientAppId;

	public int RequiredClientBuildVersion;

	public bool GmEnabled;

	public readonly HashSet<string> GmOperationAllowedIps = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

	public ChatConfig Chat = new ChatConfig();

	public ClanConfig Clan = new ClanConfig();

	public DualistConfig Dualist = new DualistConfig();

	public GachaConfig Gacha = new GachaConfig();

	public LadderConfig Ladder = new LadderConfig();

	public CharacterDeleteConfig CharacterDelete = new CharacterDeleteConfig();

	public BotEngineConfig BotEngine = new BotEngineConfig();

	public GameplayClockConfig GameplayClock = new GameplayClockConfig();

	private const byte MinLadderMapId = 100;

	private const int GachaMaxPrice = 100000000;

	public DbConfig Db = new DbConfig();

	public DbConfig UserDb = new DbConfig();

	public DbConfig LogDb = new DbConfig();

	public readonly List<(string Ip, int Port)> Brokers = new List<(string, int)>();

	public string SourcePath { get; private set; } = "";


	public ClientHashSettings ClientHashes => Volatile.Read(ref _clientHashes);

	public LauncherBuildIdentity? RequiredClientBuild
	{
		get
		{
			if (RequiredClientAppId <= 0)
			{
				return null;
			}
			return new LauncherBuildIdentity(RequiredClientAppId, RequiredClientBuildVersion);
		}
	}

	internal static byte[] ParseLadderMaps(string value)
	{
		List<byte> list = new List<byte>();
		string[] array = value.Split(new char[3] { ',', ';', ' ' }, StringSplitOptions.RemoveEmptyEntries);
		for (int i = 0; i < array.Length; i++)
		{
			if (byte.TryParse(array[i], out var result) && result >= 100 && !list.Contains(result))
			{
				list.Add(result);
			}
		}
		if (list.Count != 0)
		{
			return list.ToArray();
		}
		return new byte[2] { 171, 172 };
	}

	public static WorldConfig Load(string path)
	{
		WorldConfig worldConfig = new WorldConfig();
		worldConfig.SourcePath = path;
		if (!File.Exists(path))
		{
			Log.Warn("config", "No se encontró worldserver.ini en {0}; se usarán los valores predeterminados.", path);
			worldConfig.Brokers.Add((worldConfig.BrokerIp, worldConfig.BrokerPort));
			return worldConfig;
		}
		IniFile iniFile = new IniFile(path);
		worldConfig.ServerId = iniFile.GetValue("Server", "ServerId", worldConfig.ServerId);
		worldConfig.MaxUser = iniFile.GetValue("Server", "MaxUser", worldConfig.MaxUser);
		worldConfig.MaxField = iniFile.GetValue("Server", "MaxField", worldConfig.MaxField);
		worldConfig.Port = iniFile.GetValue("Server", "Port", worldConfig.Port);
		worldConfig.ListenAddress = RakionServer.Common.ListenAddress.Parse(iniFile.GetValue("Server", "ListenIP", ""));
		worldConfig.UdpPort1 = iniFile.GetValue("UDP", "Port1", worldConfig.Port);
		worldConfig.UdpPort2 = iniFile.GetValue("UDP", "Port2", worldConfig.Port + 1);
		worldConfig.UdpRelayCompatibilityEnabled = iniFile.GetBool("UDP", "RelayCompatibilityEnabled", worldConfig.UdpRelayCompatibilityEnabled);
		worldConfig.UdpNativeRelayEnabled = iniFile.GetBool("UDP", "NativeRelay", worldConfig.UdpNativeRelayEnabled);
		worldConfig.ForceTunneling = iniFile.GetBool("UDP", "ForceTunneling", worldConfig.ForceTunneling);
		worldConfig.UdpRelayPacketsPerSecond = Math.Max(1, iniFile.GetValue("UDP", "RelayPacketsPerSecond", worldConfig.UdpRelayPacketsPerSecond));
		worldConfig.UdpRelayBurst = Math.Max(worldConfig.UdpRelayPacketsPerSecond, iniFile.GetValue("UDP", "RelayBurst", worldConfig.UdpRelayBurst));
		worldConfig.UdpPublicAddress = ((IPAddress.TryParse(iniFile.GetValue("UDP", "PublicIP", "").Trim(), out IPAddress address) && address.AddressFamily == AddressFamily.InterNetwork) ? address : null);
		worldConfig.GameplayClock.TickMode = GameplayClockPolicy.ParseMode(iniFile.GetValue("Gameplay", "TickMode", ""), worldConfig.GameplayClock.TickMode);
		worldConfig.GameplayClock.TickIntervalMs = Math.Clamp(iniFile.GetValue("Gameplay", "TickIntervalMs", worldConfig.GameplayClock.TickIntervalMs), 20, 5000);
		worldConfig.GameplayClock.StatusBeatMs = Math.Clamp(iniFile.GetValue("Gameplay", "StatusBeatMs", worldConfig.GameplayClock.StatusBeatMs), 0, 60000);
		worldConfig.BrokerIp = iniFile.GetValue("Broker", "IP", worldConfig.BrokerIp);
		worldConfig.BrokerPort = iniFile.GetValue("Broker", "Port", worldConfig.BrokerPort);
		worldConfig.BrokerCode = iniFile.GetValue("Broker", "Code", worldConfig.BrokerCode);
		worldConfig.Buddy = new BuddyEndpoint(iniFile.GetValue("Buddy", "IP", worldConfig.Buddy.Ip), (ushort)Math.Clamp(iniFile.GetValue("Buddy", "Port", worldConfig.Buddy.Port), 1, 65535));
		worldConfig.AuthType = iniFile.GetValue("Authentication", "Type", worldConfig.AuthType);
		worldConfig.AuthHost = iniFile.GetValue("Authentication", "Host", worldConfig.AuthHost);
		worldConfig.AuthPort = iniFile.GetValue("Authentication", "Port", worldConfig.AuthPort);
		worldConfig.AuthPage = iniFile.GetValue("Authentication", "AuthPage", worldConfig.AuthPage);
		worldConfig.AllowPasswordLogin = iniFile.GetBool("Authentication", "AllowPasswordLogin", worldConfig.AllowPasswordLogin);
		worldConfig.ClientHashEnforced = iniFile.GetValue("Client", "EnforceMD5", worldConfig.ClientHashEnforced ? 1 : 0) != 0;
		worldConfig.UpdateClientHashes(iniFile.GetValue("Client", "MD5_1", "").Trim(), iniFile.GetValue("Client", "MD5_2", "").Trim());
		worldConfig.RequiredClientAppId = iniFile.GetValue("Client", "RequiredAppId", worldConfig.RequiredClientAppId);
		worldConfig.RequiredClientBuildVersion = iniFile.GetValue("Client", "RequiredBuildVersion", worldConfig.RequiredClientBuildVersion);
		ValidateClientHashes(worldConfig);
		worldConfig.GmEnabled = iniFile.GetValue("GM", "Enabled", worldConfig.GmEnabled ? 1 : 0) != 0;
		string[] array = iniFile.GetValue("GM", "AllowedIPs", "").Split(new char[2] { ',', ';' }, StringSplitOptions.RemoveEmptyEntries);
		foreach (string text in array)
		{
			worldConfig.GmOperationAllowedIps.Add(text.Trim());
		}
		worldConfig.Chat.Enabled = iniFile.GetBool("Chat", "Enabled", worldConfig.Chat.Enabled);
		worldConfig.Chat.AbuseFile = ResolveRelativePath(path, iniFile.GetValue("Chat", "AbuseFile", worldConfig.Chat.AbuseFile));
		worldConfig.Chat.Burst = Math.Clamp(iniFile.GetValue("Chat", "Burst", worldConfig.Chat.Burst), 1, 100);
		worldConfig.Chat.WindowSeconds = Math.Clamp(iniFile.GetValue("Chat", "WindowSeconds", worldConfig.Chat.WindowSeconds), 1, 300);
		worldConfig.Chat.RepeatLimit = Math.Clamp(iniFile.GetValue("Chat", "RepeatLimit", worldConfig.Chat.RepeatLimit), 2, 20);
		worldConfig.Chat.RepeatWindowSeconds = Math.Clamp(iniFile.GetValue("Chat", "RepeatWindowSeconds", worldConfig.Chat.RepeatWindowSeconds), 1, 300);
		worldConfig.Chat.AutoMuteSeconds = Math.Clamp(iniFile.GetValue("Chat", "AutoMuteSeconds", worldConfig.Chat.AutoMuteSeconds), 1, 86400);
		worldConfig.StageBossBoxChancePercent = Math.Clamp(iniFile.GetValue("Stage", "BossBoxChance", worldConfig.StageBossBoxChancePercent), 0, 100);
		worldConfig.Ladder.Port = Math.Clamp(iniFile.GetValue("Ladder", "Port", worldConfig.Ladder.Port), 0, 65535);
		worldConfig.Ladder.Maps = ParseLadderMaps(iniFile.GetValue("Ladder", "Maps", "171,172"));
		worldConfig.Ladder.Mode = (byte)((iniFile.GetValue("Ladder", "Mode", worldConfig.Ladder.Mode) == 2) ? 2 : 3);
		worldConfig.Ladder.Rounds = (byte)Math.Clamp(iniFile.GetValue("Ladder", "Rounds", worldConfig.Ladder.Rounds), 1, 9);
		LadderRules.WinBonus = Math.Clamp(iniFile.GetValue("Ladder", "WinPoints", 20), 1, 2000) - 20;
		worldConfig.Ladder.Kills = (byte)Math.Clamp(iniFile.GetValue("Ladder", "Kills", worldConfig.Ladder.Kills), 1, 50);
		worldConfig.Ladder.DurationSeconds = (ushort)Math.Clamp(iniFile.GetValue("Ladder", "DurationSec", worldConfig.Ladder.DurationSeconds), 60, 3600);
		worldConfig.Clan.Enabled = iniFile.GetBool("Clan", "Enabled", worldConfig.Clan.Enabled);
		worldConfig.Clan.MaxMembers = Math.Clamp(iniFile.GetValue("Clan", "MaxMembers", worldConfig.Clan.MaxMembers), 1, 99);
		worldConfig.Clan.TreeMaxChildren = Math.Clamp(iniFile.GetValue("Clan", "TreeMaxChildren", worldConfig.Clan.TreeMaxChildren), 1, 7);
		worldConfig.Clan.WarWinExp = Math.Clamp(iniFile.GetValue("Clan", "WarWinExp", worldConfig.Clan.WarWinExp), 0, 100000);
		worldConfig.Clan.WarDrawExp = Math.Clamp(iniFile.GetValue("Clan", "WarDrawExp", worldConfig.Clan.WarDrawExp), 0, 100000);
		worldConfig.Clan.WarLoseExp = Math.Clamp(iniFile.GetValue("Clan", "WarLoseExp", worldConfig.Clan.WarLoseExp), 0, 100000);
		worldConfig.Dualist.RequiredLevel = Math.Clamp(iniFile.GetValue("Dualist", "RequiredLevel", worldConfig.Dualist.RequiredLevel), 0, 255);
		string text2 = iniFile.GetValue("Dualist", "Notice", "").Trim();
		if (text2.Length > 0)
		{
			worldConfig.Dualist.Notice = text2;
		}
		worldConfig.Gacha.DrawCash = Math.Clamp(iniFile.GetValue("Gacha", "DrawCash", worldConfig.Gacha.DrawCash), 0, 100000000);
		worldConfig.Gacha.RedrawCash = Math.Clamp(iniFile.GetValue("Gacha", "RedrawCash", worldConfig.Gacha.RedrawCash), 0, 100000000);
		worldConfig.Gacha.PreviewGold = Math.Clamp(iniFile.GetValue("Gacha", "PreviewGold", worldConfig.Gacha.PreviewGold), 0, 100000000);
		worldConfig.CharacterDelete.Enabled = iniFile.GetBool("MailSender", "Enabled", worldConfig.CharacterDelete.Enabled);
		worldConfig.CharacterDelete.Sender = iniFile.GetValue("MailSender", "Sender", worldConfig.CharacterDelete.Sender).Trim();
		string text3 = iniFile.GetValue("MailSender", "PickupFolder", worldConfig.CharacterDelete.PickupFolder).Trim();
		worldConfig.CharacterDelete.PickupFolder = ((text3.Length == 0) ? "" : ResolveRelativePath(path, text3));
		worldConfig.CharacterDelete.Subject = iniFile.GetValue("EMail", "CharacterDeleteSubject", worldConfig.CharacterDelete.Subject);
		worldConfig.CharacterDelete.BodyFileName = iniFile.GetValue("EMail", "CharacterDeleteBodyFileName", worldConfig.CharacterDelete.BodyFileName);
		worldConfig.CharacterDelete.BaseDirectory = Path.GetDirectoryName(Path.GetFullPath(path)) ?? Environment.CurrentDirectory;
		worldConfig.BotEngine.Enabled = iniFile.GetBool("BotEngine", "Enabled", worldConfig.BotEngine.Enabled);
		worldConfig.BotEngine.HostPath = ResolveRelativePath(path, iniFile.GetValue("BotEngine", "HostPath", worldConfig.BotEngine.HostPath));
		worldConfig.BotEngine.ClientRoot = ResolveRelativePath(path, iniFile.GetValue("BotEngine", "ClientRoot", worldConfig.BotEngine.ClientRoot));
		worldConfig.BotEngine.StartupTimeoutSeconds = Math.Clamp(iniFile.GetValue("BotEngine", "StartupTimeoutSeconds", worldConfig.BotEngine.StartupTimeoutSeconds), 1, 120);
		worldConfig.BotEngine.ShutdownTimeoutSeconds = Math.Clamp(iniFile.GetValue("BotEngine", "ShutdownTimeoutSeconds", worldConfig.BotEngine.ShutdownTimeoutSeconds), 1, 30);
		worldConfig.BotEngine.MaxBotsPerField = Math.Clamp(iniFile.GetValue("BotEngine", "MaxBotsPerField", worldConfig.BotEngine.MaxBotsPerField), 1, 4);
		worldConfig.BotEngine.Pruebas925 = iniFile.GetBool("BotEngine", "Pruebas925", worldConfig.BotEngine.Pruebas925);
		LoadDb(iniFile, "DB", worldConfig.Db);
		LoadDb(iniFile, "USERDB", worldConfig.UserDb);
		LoadDb(iniFile, "LOGDB", worldConfig.LogDb);
		int value = iniFile.GetValue("ServerList", "Count", 0);
		for (int j = 0; j < value; j++)
		{
			string value2 = iniFile.GetValue("ServerList", "IP" + j, "");
			int value3 = iniFile.GetValue("ServerList", "Port" + j, worldConfig.BrokerPort);
			if (value2.Length > 0)
			{
				worldConfig.Brokers.Add((value2, value3));
			}
		}
		if (worldConfig.Brokers.Count == 0)
		{
			worldConfig.Brokers.Add((worldConfig.BrokerIp, worldConfig.BrokerPort));
		}
		return worldConfig;
	}

	private static string ResolveRelativePath(string iniPath, string value)
	{
		if (Path.IsPathRooted(value))
		{
			return value;
		}
		return Path.Combine(Path.GetDirectoryName(Path.GetFullPath(iniPath)) ?? Environment.CurrentDirectory, value);
	}

	private static void ValidateClientHashes(WorldConfig cfg)
	{
		ClientHashSettings clientHashes = cfg.ClientHashes;
		bool flag = ClientHashPolicy.IsMd5(clientHashes.Md5_1);
		bool flag2 = ClientHashPolicy.IsMd5(clientHashes.Md5_2);
		if ((!string.IsNullOrEmpty(clientHashes.Md5_1) && !flag) || (!string.IsNullOrEmpty(clientHashes.Md5_2) && !flag2))
		{
			throw new InvalidDataException("[Client] MD5_1/MD5_2 devem ter 32 dígitos hexadecimais");
		}
		if (cfg.ClientHashEnforced && (!flag || !flag2))
		{
			throw new InvalidDataException("[Client] EnforceMD5=1 exige MD5_1 e MD5_2 válidos");
		}
		if (cfg.RequiredClientAppId == 0 != (cfg.RequiredClientBuildVersion == 0) || cfg.RequiredClientAppId < 0 || cfg.RequiredClientBuildVersion < 0)
		{
			throw new InvalidDataException("[Client] RequiredAppId e RequiredBuildVersion devem ser zero ou positivos juntos");
		}
	}

	public void UpdateClientHashes(string md5_1, string md5_2)
	{
		Volatile.Write(ref _clientHashes, new ClientHashSettings(ClientHashEnforced, md5_1, md5_2));
	}

	public bool ReloadGmPolicy()
	{
		if (string.IsNullOrWhiteSpace(SourcePath) || !File.Exists(SourcePath))
		{
			return false;
		}
		bool flag = new IniFile(SourcePath).GetValue("GM", "Enabled", GmEnabled ? 1 : 0) != 0;
		if (flag == GmEnabled)
		{
			return false;
		}
		GmEnabled = flag;
		return true;
	}

	private static void LoadDb(IniFile ini, string section, DbConfig db)
	{
		if (ini.HasSection(section))
		{
			db.Ip = ini.GetValue(section, "IP", db.Ip);
			db.Port = ini.GetValue(section, "Port", db.Port);
			db.User = ini.GetValue(section, "User", db.User);
			db.Pass = ini.GetValue(section, "Pass", db.Pass);
			db.Name = ini.GetValue(section, "Name", db.Name);
		}
	}

	public void LogSummary()
	{
		Log.Info("config", "ServerId={0} MaxUser={1} MaxField={2} TCP={3} UDP={4}/{5}", ServerId, MaxUser, MaxField, Port, UdpPort1, UdpPort2);
		Log.Info("config", "Broker={0}:{1}  DB={2}@{3}:{4}/{5}  Auth.Type={6} GM={7}", BrokerIp, BrokerPort, Db.User, Db.Ip, Db.Port, Db.Name, AuthType, GmEnabled ? "on" : "off");
		Log.Info("config", "Chat moderation={0} burst={1}/{2}s abuse='{3}'", Chat.Enabled ? "on" : "off", Chat.Burst, Chat.WindowSeconds, Chat.AbuseFile);
		Log.Info("config", "Clan={0} members={1} treeChildren={2}", Clan.Enabled ? "on" : "off", Clan.MaxMembers, Clan.TreeMaxChildren);
		if (Dualist.RequiredLevel > 0)
		{
			Log.Info("config", "Dualist: hace falta un personaje Lv {0}+ en la cuenta", Dualist.RequiredLevel);
		}
		Log.Info("config", "Gacha: Draw {0} cash, Redraw {1} cash, Preview {2} oro", Gacha.DrawCash, Gacha.RedrawCash, Gacha.PreviewGold);
		Log.Info("config", "Character delete pickup={0} folder='{1}'", CharacterDelete.Enabled ? "on" : "off", CharacterDelete.PickupFolder);
		Log.Info("config", "Bot Engine={0} maxBots={1} pruebas925={2}", BotEngine.Enabled ? "on" : "off", BotEngine.MaxBotsPerField, BotEngine.Pruebas925 ? "on" : "off");
		Log.Info("config", "GameplayClock tick={0} interval={1}ms heartbeat48={2}", GameplayClockPolicy.FormatMode(GameplayClock.TickMode), GameplayClock.TickIntervalMs, (GameplayClock.StatusBeatMs == 0) ? "off" : (GameplayClock.StatusBeatMs + "ms"));
	}
}
