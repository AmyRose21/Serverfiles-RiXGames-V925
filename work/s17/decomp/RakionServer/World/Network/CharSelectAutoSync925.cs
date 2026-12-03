using System;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Threading;

namespace RakionServer.World.Network;

public static class CharSelectAutoSync925
{
	internal sealed class SyncSettings
	{
		public bool Enabled;

		public int DelayMs;

		public int StepMs;

		public int CloseMs;

		public bool AutoClose;
	}

	internal sealed class RunOwner
	{
		public object Session;

		public SyncSettings Settings;

		public int Step;

		public Timer Timer;

		public bool InCallback;

		public bool WalletOk;

		public bool AckOk;

		public bool BoxOk;

		public bool ZoneOk;

		public bool CloseOk;

		public bool ManualTakeover;
	}

	private const BindingFlags All = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;

	private static readonly object _gate = new object();

	private static volatile SyncSettings _settings;

	private static readonly ConditionalWeakTable<object, object> _pending = new ConditionalWeakTable<object, object>();

	private static Type _sessionType;

	private static MethodInfo _sendEncryptedFrame;

	private static MethodInfo _sendStorageBalances;

	private static MethodInfo _buildInventoryEnterAck;

	private static MethodInfo _sendStorageSnapshot;

	private static MethodInfo _repaintActiveZone;

	private static MethodInfo _inventoryLeaveResult;

	private static PropertyInfo _connectedProperty;

	private static PropertyInfo _activeCharIdProperty;

	private static PropertyInfo _statusProperty;

	private static PropertyInfo _slotProperty;

	private static FieldInfo _inventoryUiStateField;

	private static PropertyInfo _uiIsOpenProperty;

	private static MethodInfo _logInfo;

	private static bool _planFailed;

	[SpecialName]
	private static SyncSettings get_Current()
	{
		if (_settings == null)
		{
			_settings = LoadSettings();
		}
		return _settings;
	}

	internal static SyncSettings LoadSettings()
	{
		SyncSettings obj = new SyncSettings
		{
			Enabled = (Environment.GetEnvironmentVariable("RAKION_V925_LOBBY_AUTO_SYNC") == "1"),
			DelayMs = ParseMs(Environment.GetEnvironmentVariable("RAKION_V925_LOBBY_AUTO_SYNC_MS"), 250),
			StepMs = ParseMs(Environment.GetEnvironmentVariable("RAKION_V925_LOBBY_AUTO_SYNC_STEP_MS"), 900),
			CloseMs = ParseMs(Environment.GetEnvironmentVariable("RAKION_V925_LOBBY_AUTO_SYNC_CLOSE_MS"), 150)
		};
		string environmentVariable = Environment.GetEnvironmentVariable("RAKION_V925_LOBBY_AUTO_CLOSE");
		obj.AutoClose = !(environmentVariable == "0");
		return obj;
	}

	internal static int ParseMs(string P_0, int P_1)
	{
		if (string.IsNullOrWhiteSpace(P_0))
		{
			return P_1;
		}
		if (!int.TryParse(P_0.Trim(), out var result))
		{
			return P_1;
		}
		if (result < 0)
		{
			return 0;
		}
		if (result > 30000)
		{
			return 30000;
		}
		return result;
	}

	public static void Apply(object P_0)
	{
		try
		{
			if (P_0 == null)
			{
				return;
			}
			SyncSettings current = get_Current();
			if (current == null || !current.Enabled)
			{
				return;
			}
			RunOwner runOwner = new RunOwner();
			runOwner.Session = P_0;
			runOwner.Settings = current;
			runOwner.Step = 0;
			runOwner.Timer = new Timer(RunStep, runOwner, current.DelayMs, -1);
			RunOwner value = runOwner;
			lock (_gate)
			{
				CancelPending(P_0);
				try
				{
					_pending.Add(P_0, value);
				}
				catch
				{
				}
			}
		}
		catch
		{
		}
	}

	private static void CancelPending(object P_0)
	{
		try
		{
			if (!_pending.TryGetValue(P_0, out var value))
			{
				return;
			}
			try
			{
				_pending.Remove(P_0);
			}
			catch
			{
			}
			if (!(value is RunOwner { Timer: var timer } runOwner))
			{
				return;
			}
			runOwner.Timer = null;
			if (timer != null)
			{
				try
				{
					timer.Dispose();
					return;
				}
				catch
				{
					return;
				}
			}
		}
		catch
		{
		}
	}

	private static void RunStep(object P_0)
	{
		if (!(P_0 is RunOwner { InCallback: false } runOwner))
		{
			return;
		}
		runOwner.InCallback = true;
		try
		{
			if (runOwner.Step == 0)
			{
				StepAck(runOwner);
			}
			else if (runOwner.Step == 1)
			{
				StepMoves(runOwner);
			}
			else if (runOwner.Step == 2)
			{
				StepClose(runOwner);
			}
		}
		catch
		{
		}
		finally
		{
			runOwner.InCallback = false;
		}
	}

	private static void StepAck(RunOwner P_0)
	{
		object session = P_0.Session;
		if (!SessionAlive(session))
		{
			Abort(P_0);
			return;
		}
		if (ServerUiOpen(session))
		{
			P_0.ManualTakeover = true;
			Abort(P_0);
			LogResult(P_0, "inventario abierto por el jugador");
			return;
		}
		P_0.WalletOk = TryInvoke(_sendStorageBalances, session, null);
		if (TryInvokeResult(_buildInventoryEnterAck, session, (byte)0) is byte[] array)
		{
			P_0.AckOk = TrySend(session, array);
		}
		P_0.BoxOk = TryInvoke(_sendStorageSnapshot, session, null);
		P_0.Step = 1;
		if (!ReArm(P_0, P_0.Settings.StepMs))
		{
			Abort(P_0);
		}
	}

	private static void StepMoves(RunOwner P_0)
	{
		object session = P_0.Session;
		if (!SessionAlive(session))
		{
			Abort(P_0);
			return;
		}
		if (ServerUiOpen(session))
		{
			P_0.ManualTakeover = true;
			Finish(P_0, "inventario abierto por el jugador");
			return;
		}
		P_0.ZoneOk = TryInvoke(_repaintActiveZone, session, null);
		if (!P_0.Settings.AutoClose)
		{
			Finish(P_0, null);
			return;
		}
		P_0.Step = 2;
		if (!ReArm(P_0, P_0.Settings.CloseMs))
		{
			Abort(P_0);
		}
	}

	private static void StepClose(RunOwner P_0)
	{
		object session = P_0.Session;
		if (!SessionAlive(session))
		{
			Finish(P_0, null);
			return;
		}
		if (ServerUiOpen(session))
		{
			P_0.ManualTakeover = true;
			Finish(P_0, "inventario abierto por el jugador");
			return;
		}
		if (TryInvokeResult(_inventoryLeaveResult, null, (byte)0) is byte[] array)
		{
			P_0.CloseOk = TrySend(session, array);
		}
		Finish(P_0, null);
	}

	private static bool ReArm(RunOwner P_0, int P_1)
	{
		try
		{
			return P_0.Timer?.Change(P_1, -1) ?? false;
		}
		catch
		{
			return false;
		}
	}

	private static void Abort(RunOwner P_0)
	{
		try
		{
			Timer timer = P_0.Timer;
			P_0.Timer = null;
			if (timer != null)
			{
				try
				{
					timer.Dispose();
					return;
				}
				catch
				{
					return;
				}
			}
		}
		catch
		{
		}
	}

	private static void Finish(RunOwner P_0, string P_1)
	{
		Abort(P_0);
		LogResult(P_0, P_1);
	}

	private static void LogResult(RunOwner P_0, string P_1)
	{
		try
		{
			string text = "[{0}] auto-sync de inventario en el lobby: cartera=" + (P_0.WalletOk ? "ok" : "no") + ", ack 0x2C=" + (P_0.AckOk ? "ok" : "no") + ", caja 0xE7=" + (P_0.BoxOk ? "ok" : "no") + ", zona activa=" + (P_0.ZoneOk ? "ok" : "no");
			if (P_0.Settings != null && P_0.Settings.AutoClose)
			{
				text = text + ", cierre 0x2D=" + (P_0.CloseOk ? "ok" : "no");
			}
			if (P_1 != null)
			{
				text = text + " (" + P_1 + ")";
			}
			object obj = null;
			try
			{
				obj = _slotProperty?.GetValue(P_0.Session, null);
			}
			catch
			{
			}
			LogInfo(P_0.Session, text, obj);
		}
		catch
		{
		}
	}

	internal static bool SessionAlive(object P_0)
	{
		try
		{
			if (!ResolvePlan(P_0))
			{
				return false;
			}
			if (_connectedProperty != null)
			{
				object value = _connectedProperty.GetValue(P_0, null);
				if (value == null || !(value is bool) || !(bool)value)
				{
					return false;
				}
			}
			if (_activeCharIdProperty != null)
			{
				object value2 = _activeCharIdProperty.GetValue(P_0, null);
				if (value2 == null || !(value2 is int num) || num <= 0)
				{
					return false;
				}
			}
			if (_statusProperty != null)
			{
				object value3 = _statusProperty.GetValue(P_0, null);
				if (value3 == null || !(value3 is byte b) || b != 2)
				{
					return false;
				}
			}
			return true;
		}
		catch
		{
			return false;
		}
	}

	internal static bool ServerUiOpen(object P_0)
	{
		try
		{
			if (_inventoryUiStateField == null || _uiIsOpenProperty == null)
			{
				return false;
			}
			object value = _inventoryUiStateField.GetValue(P_0);
			if (value == null)
			{
				return false;
			}
			object value2 = _uiIsOpenProperty.GetValue(value, null);
			if (value2 == null || !(value2 is bool result))
			{
				return false;
			}
			return result;
		}
		catch
		{
			return false;
		}
	}

	internal static bool ResolvePlan(object P_0)
	{
		try
		{
			if (_planFailed)
			{
				return false;
			}
			if (_sendEncryptedFrame != null)
			{
				return true;
			}
			if (P_0 == null)
			{
				return false;
			}
			Type type = (_sessionType = P_0.GetType());
			_connectedProperty = type.GetProperty("Connected", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
			_activeCharIdProperty = type.GetProperty("ActiveCharId", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
			_statusProperty = type.GetProperty("Status", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
			_slotProperty = type.GetProperty("Slot", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
			_sendEncryptedFrame = type.GetMethod("SendEncryptedFrame", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic, null, new Type[1] { typeof(byte[]) }, null);
			_sendStorageBalances = type.GetMethod("SendStorageBalances", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic, null, Type.EmptyTypes, null);
			_buildInventoryEnterAck = type.GetMethod("BuildInventoryEnterAck", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic, null, new Type[1] { typeof(byte) }, null);
			_sendStorageSnapshot = type.GetMethod("SendStorageSnapshot925", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic, null, Type.EmptyTypes, null);
			_repaintActiveZone = type.GetMethod("RepaintActiveZone925", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic, null, Type.EmptyTypes, null);
			_inventoryUiStateField = type.GetField("_inventoryUiState", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
			if (_inventoryUiStateField != null)
			{
				_uiIsOpenProperty = _inventoryUiStateField.FieldType.GetProperty("IsOpen", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
			}
			Type type2 = typeof(CharSelectAutoSync925).Assembly.GetType("RakionServer.World.Network.LobbyFrames");
			if (type2 == null)
			{
				type2 = type.Assembly.GetType("RakionServer.World.Network.LobbyFrames");
			}
			if (type2 != null)
			{
				_inventoryLeaveResult = type2.GetMethod("InventoryLeaveResult", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic, null, new Type[1] { typeof(byte) }, null);
			}
			if (_sendEncryptedFrame == null || _buildInventoryEnterAck == null || _sendStorageSnapshot == null || _repaintActiveZone == null)
			{
				_planFailed = true;
				return false;
			}
			return true;
		}
		catch
		{
			_planFailed = true;
			return false;
		}
	}

	private static bool TryInvoke(MethodInfo P_0, object P_1, object P_2)
	{
		try
		{
			if (P_0 == null)
			{
				return false;
			}
			P_0.Invoke(P_1, (P_2 == null) ? null : new object[1] { P_2 });
			return true;
		}
		catch
		{
			return false;
		}
	}

	private static object TryInvokeResult(MethodInfo P_0, object P_1, object P_2)
	{
		try
		{
			if (P_0 == null)
			{
				return null;
			}
			return P_0.Invoke(P_1, (P_2 == null) ? null : new object[1] { P_2 });
		}
		catch
		{
			return null;
		}
	}

	private static bool TrySend(object P_0, byte[] P_1)
	{
		try
		{
			if (P_0 == null || P_1 == null || _sendEncryptedFrame == null)
			{
				return false;
			}
			object[] parameters = new object[1] { P_1 };
			_sendEncryptedFrame.Invoke(P_0, parameters);
			return true;
		}
		catch
		{
			return false;
		}
	}

	private static void LogInfo(object P_0, string P_1, object P_2)
	{
		try
		{
			MethodInfo methodInfo = _logInfo;
			if (methodInfo == null)
			{
				Type type = Type.GetType("RakionServer.Common.Log, RakionServer.Common");
				if (type == null)
				{
					try
					{
						AssemblyName[] referencedAssemblies = typeof(CharSelectAutoSync925).Assembly.GetReferencedAssemblies();
						foreach (AssemblyName assemblyName in referencedAssemblies)
						{
							if (assemblyName.Name == "RakionServer.Common")
							{
								type = Assembly.Load(assemblyName).GetType("RakionServer.Common.Log");
								break;
							}
						}
					}
					catch
					{
					}
					if (type == null)
					{
						return;
					}
				}
				methodInfo = (_logInfo = type.GetMethod("Info", BindingFlags.Static | BindingFlags.Public, null, new Type[3]
				{
					typeof(string),
					typeof(string),
					typeof(object[])
				}, null));
			}
			if (methodInfo != null)
			{
				object[] parameters = new object[3]
				{
					"login",
					P_1,
					new object[1] { P_2 }
				};
				methodInfo.Invoke(null, parameters);
			}
		}
		catch
		{
		}
	}
}
