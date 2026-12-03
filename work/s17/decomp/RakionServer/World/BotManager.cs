using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using RakionServer.Common;
using RakionServer.World.Domain;
using RakionServer.World.Network;

namespace RakionServer.World;

public sealed class BotManager
{
	public readonly record struct AddBotResult(bool Ok, string Message, int Seat, BotPlayer? Bot);

	private static readonly string[] BotNames = new string[10] { "Rok", "Karion", "Ares", "Vyl", "Drak", "Nyx", "Zair", "Brutus", "Kael", "Thorn" };

	private int _nameSeq;

	private readonly object _lifecycleFileLock = new object();

	private readonly string _lifecyclePath;

	private const string DefaultLifecyclePath = "C:\\temp\\bot_lifecycle.txt";

	public BotManager()
		: this("C:\\temp\\bot_lifecycle.txt")
	{
	}

	internal BotManager(string lifecyclePath)
	{
		_lifecyclePath = lifecyclePath;
	}

	public AddBotResult ReserveBot(Field field, ClientSession host, BotDifficulty difficulty)
	{
		lock (field.SyncRoot)
		{
			PlayerRec playerRec = field.FindRec(host);
			if (playerRec == null)
			{
				return new AddBotResult(Ok: false, "voce no esta en la sala", -1, null);
			}
			if (field.MasterSlot != playerRec.Slot)
			{
				return new AddBotResult(Ok: false, "so el dono de la sala adiciona bot", -1, null);
			}
			if (field.Phase == MatchPhase.Playing || field.State == 2)
			{
				return new AddBotResult(Ok: false, "partida en andamento", -1, null);
			}
			if (field.Mode == 0)
			{
				return new AddBotResult(Ok: false, "bots so en sala competitiva (PvP)", -1, null);
			}
			byte team = (byte)(playerRec.Team ^ 1u);
			byte level = (byte)((host.CharLevel == 0) ? 1 : host.CharLevel);
			byte charClass = (byte)((host.CharClass == 0) ? 1 : host.CharClass);
			BotPlayer bot = CreateBot(team, level, charClass, difficulty);
			int num = field.AddBot(bot, team);
			if (num < 0)
			{
				return new AddBotResult(Ok: false, "time cheio", -1, null);
			}
			field.Slots[num].State = 0;
			return new AddBotResult(Ok: true, "bot reservado", num, bot);
		}
	}

	public bool PublishReservation(Field field, ClientSession host, AddBotResult reservation)
	{
		if (!reservation.Ok || reservation.Bot == null)
		{
			return false;
		}
		lock (field.SyncRoot)
		{
			PlayerRec playerRec = field.RecAt((byte)reservation.Seat);
			if (playerRec?.Bot != reservation.Bot || field.FindRec(host) == null || field.Phase == MatchPhase.Playing || field.State == 2)
			{
				return false;
			}
			playerRec.State = 2;
			playerRec.WeaponState = 1;
			playerRec.Dead = false;
			RoomRosterFrames.BroadcastPlayerJoined(field, playerRec);
			return true;
		}
	}

	public bool ConfirmReservation(Field field, ClientSession host, AddBotResult reservation)
	{
		if (!reservation.Ok || reservation.Bot == null)
		{
			return false;
		}
		lock (field.SyncRoot)
		{
			if (field.RecAt((byte)reservation.Seat)?.Bot != reservation.Bot || field.FindRec(host) == null)
			{
				return false;
			}
			reservation.Bot.AttachEngine();
			Log.Ok("bot", "[{0}] bot nativo '{1}' -> field {2} seat {3}", host.Slot, reservation.Bot.Name, field.Id, reservation.Seat);
			return true;
		}
	}

	public void RollbackReservation(Field field, AddBotResult reservation)
	{
		if (!reservation.Ok || reservation.Bot == null)
		{
			return;
		}
		lock (field.SyncRoot)
		{
			if (field.RecAt((byte)reservation.Seat)?.Bot == reservation.Bot && field.RemoveBot((byte)reservation.Seat))
			{
				field.BroadcastLobby(BuildLeave((byte)reservation.Seat));
			}
		}
	}

	private BotPlayer CreateBot(byte team, byte level, byte charClass, BotDifficulty difficulty)
	{
		BotPlayer botPlayer = new BotPlayer();
		botPlayer.Name = NextName();
		botPlayer.Level = level;
		botPlayer.CharClass = charClass;
		botPlayer.Team = team;
		botPlayer.Difficulty = difficulty;
		botPlayer.Profile = BotProfile.For(difficulty);
		botPlayer.InitHealth(level);
		return botPlayer;
	}

	public bool RemoveBot(Field field, byte seat)
	{
		lock (field.SyncRoot)
		{
			if (!field.RemoveBot(seat))
			{
				return false;
			}
			field.BroadcastLobby(BuildLeave(seat));
		}
		PublishBotLifecycles(field);
		return true;
	}

	public void PublishMatchSpawns(Field field)
	{
		lock (field.SyncRoot)
		{
			foreach (PlayerRec botSlot in field.BotSlots)
			{
				botSlot.State = 4;
				botSlot.Dead = false;
				field.BroadcastField(69, FieldLifecycleFrames.Spawn((byte)botSlot.Slot));
			}
		}
	}

	public void SendMatchSpawnsTo(ClientSession session, Field field)
	{
		bool flag = false;
		lock (field.SyncRoot)
		{
			foreach (PlayerRec botSlot in field.BotSlots)
			{
				botSlot.State = 4;
				botSlot.Dead = false;
				session.SendMessage(69, FieldLifecycleFrames.Spawn((byte)botSlot.Slot));
				botSlot.Bot.RefreshLifecycle();
				flag = true;
			}
		}
		if (flag)
		{
			PublishBotLifecycles(field);
		}
	}

	public void SendInitialStateTo(ClientSession session, Field field, byte[] stateBlob)
	{
		lock (field.SyncRoot)
		{
			foreach (PlayerRec botSlot in field.BotSlots)
			{
				using PacketWriter packetWriter = new PacketWriter();
				packetWriter.WriteByte((byte)botSlot.Slot).WriteWord((ushort)stateBlob.Length).WriteBytes(stateBlob);
				session.SendMessage(75, packetWriter.ToArray());
			}
		}
	}

	public int RemoveAllBots(Field field)
	{
		int num = 0;
		lock (field.SyncRoot)
		{
			PlayerRec[] slots = field.Slots;
			foreach (PlayerRec playerRec in slots)
			{
				if (playerRec.Bot != null)
				{
					byte seat = (byte)playerRec.Slot;
					if (field.RemoveBot(seat))
					{
						field.BroadcastLobby(BuildLeave(seat));
						num++;
					}
				}
			}
			if (num > 0)
			{
				Log.Info("bot", "field {0}: {1} bot(s) removido(s)", field.Id, num);
			}
		}
		if (num > 0)
		{
			PublishBotLifecycles(field);
		}
		return num;
	}

	public void PublishBotLifecycles(Field field)
	{
		StringBuilder stringBuilder = new StringBuilder();
		HashSet<int> hashSet = new HashSet<int>();
		lock (field.SyncRoot)
		{
			foreach (PlayerRec botSlot in field.BotSlots)
			{
				BotPlayer bot = botSlot.Bot;
				stringBuilder.Append(botSlot.Slot).Append(' ').Append(field.Id)
					.Append(' ')
					.Append(bot.LifecycleSequence)
					.Append(' ')
					.Append((!bot.Alive) ? 1 : 0)
					.Append(' ')
					.Append(bot.DamageSequence)
					.Append(' ')
					.Append(bot.LastAttackerSeat)
					.Append(' ')
					.Append(bot.LastAttackerHitSequence)
					.Append(' ')
					.Append(bot.IsMoving ? 1 : 0)
					.AppendLine();
			}
			PlayerRec[] slots = field.Slots;
			for (int i = 0; i < slots.Length; i++)
			{
				IPEndPoint iPEndPoint = slots[i].Session?.UdpEndpoint;
				if (iPEndPoint != null)
				{
					hashSet.Add(iPEndPoint.Port);
				}
			}
		}
		lock (_lifecycleFileLock)
		{
			foreach (int item in hashSet)
			{
				PublishLifecycleSnapshot(ClientLifecyclePath(_lifecyclePath, item), stringBuilder.ToString());
			}
		}
	}

	internal static string ClientLifecyclePath(string basePath, int port)
	{
		object obj = Path.GetDirectoryName(basePath);
		string fileNameWithoutExtension = Path.GetFileNameWithoutExtension(basePath);
		string extension = Path.GetExtension(basePath);
		if (obj == null)
		{
			obj = "";
		}
		return Path.Combine((string)obj, $"{fileNameWithoutExtension}_{port}{extension}");
	}

	private static void PublishLifecycleSnapshot(string path, string content)
	{
		for (int i = 1; i <= 3; i++)
		{
			try
			{
				string directoryName = Path.GetDirectoryName(path);
				if (directoryName != null)
				{
					Directory.CreateDirectory(directoryName);
				}
				string text = path + ".tmp";
				File.WriteAllText(text, content, Encoding.ASCII);
				File.Move(text, path, overwrite: true);
				break;
			}
			catch (Exception ex) when (((ex is IOException || ex is UnauthorizedAccessException) ? 1 : 0) != 0)
			{
				if (i == 3)
				{
					Log.Warn("bot", "error al publicar lifecycle '{0}': {1}", path, ex.Message);
				}
				else
				{
					Thread.Sleep(3);
				}
			}
		}
	}

	private static byte[] BuildLeave(byte seat)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(58).WriteByte(seat);
		return packetWriter.ToArray();
	}

	private string NextName()
	{
		int num = Interlocked.Increment(ref _nameSeq) - 1;
		string text = BotNames[num % BotNames.Length];
		int num2 = num / BotNames.Length;
		if (num2 != 0)
		{
			return text + (num2 + 1);
		}
		return text;
	}
}
