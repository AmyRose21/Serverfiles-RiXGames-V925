using System;
using System.Reflection;

namespace RakionServer.World.Network;

public static class LoginActiveSync925
{
	private const BindingFlags All = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;

	private static readonly object _gate = new object();

	private static volatile bool _enabled = true;

	private static volatile bool _settingsLoaded;

	private static volatile bool _planFailed;

	private static Type _sessionType;

	private static PropertyInfo _connectedProperty;

	private static PropertyInfo _activeCharIdProperty;

	private static PropertyInfo _previewCharIdProperty;

	private static PropertyInfo _slotProperty;

	private static FieldInfo _potionSlotField;

	private static MethodInfo _sendStorageBalances;

	private static MethodInfo _sendStorageSnapshot;

	private static MethodInfo _sendEncryptedFrame;

	private static MethodInfo _activeZoneRecord;

	private static MethodInfo _logInfo;

	private static bool Enabled()
	{
		if (_settingsLoaded)
		{
			return _enabled;
		}
		lock (_gate)
		{
			if (!_settingsLoaded)
			{
				string environmentVariable = Environment.GetEnvironmentVariable("RAKION_V925_LOGIN_ACTIVE_SYNC");
				if (environmentVariable == null)
				{
					_enabled = true;
				}
				else
				{
					string text = environmentVariable.Trim();
					_enabled = !(text == "0") && !string.Equals(text, "off", StringComparison.OrdinalIgnoreCase) && !string.Equals(text, "false", StringComparison.OrdinalIgnoreCase);
				}
				_settingsLoaded = true;
			}
			return _enabled;
		}
	}

	private static bool BuildPlan(object P_0)
	{
		if (_planFailed)
		{
			return false;
		}
		try
		{
			lock (_gate)
			{
				if (_sessionType != null)
				{
					return true;
				}
				Type type = P_0.GetType();
				_connectedProperty = type.GetProperty("Connected", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
				_activeCharIdProperty = type.GetProperty("ActiveCharId", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
				_previewCharIdProperty = type.GetProperty("PreviewCharId", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
				_slotProperty = type.GetProperty("Slot", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
				_potionSlotField = type.GetField("_potionSlot", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
				_sendStorageBalances = type.GetMethod("SendStorageBalances", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic, null, Type.EmptyTypes, null);
				_sendStorageSnapshot = type.GetMethod("SendStorageSnapshot925", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic, null, Type.EmptyTypes, null);
				_sendEncryptedFrame = type.GetMethod("SendEncryptedFrame", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic, null, new Type[1] { typeof(byte[]) }, null);
				_activeZoneRecord = type.GetMethod("ActiveZoneRecord", BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic, null, new Type[1] { typeof(byte) }, null);
				if (_connectedProperty == null || _activeCharIdProperty == null || _previewCharIdProperty == null || _slotProperty == null || _potionSlotField == null || _sendStorageBalances == null || _sendStorageSnapshot == null || _sendEncryptedFrame == null || _activeZoneRecord == null)
				{
					_planFailed = true;
					return false;
				}
				_sessionType = type;
				return true;
			}
		}
		catch
		{
			_planFailed = true;
			return false;
		}
	}

	public static void Apply(object P_0)
	{
		try
		{
			if (P_0 != null && Enabled() && BuildPlan(P_0) && Connected(P_0))
			{
				object value = _activeCharIdProperty.GetValue(P_0, null);
				if (value is int && (int)value > 0)
				{
					object value2 = _slotProperty.GetValue(P_0, null);
					_sendStorageBalances.Invoke(P_0, null);
					_sendStorageSnapshot.Invoke(P_0, null);
					SendActiveZoneSnapshot(P_0, (int)value);
					LogInfo("[{0}] active-sync flashless v3.1: cartera=ok, caja 0xE7=ok, equipo activo=ok — vestido al entrar", value2);
				}
			}
		}
		catch
		{
		}
	}

	public static void ApplyAtLogin(object P_0)
	{
		try
		{
			if (P_0 != null && Enabled() && BuildPlan(P_0) && Connected(P_0))
			{
				object value = _previewCharIdProperty.GetValue(P_0, null);
				if (value is int && (int)value > 0)
				{
					object value2 = _slotProperty.GetValue(P_0, null);
					_sendStorageSnapshot.Invoke(P_0, null);
					SendActiveZoneSnapshot(P_0, (int)value);
					LogInfo("[{0}] active-sync de login (flashless): caja 0xE7=ok, equipo activo=ok — personaje activo vestido en el char-select", value2);
				}
			}
		}
		catch
		{
		}
	}

	private static bool Connected(object P_0)
	{
		object value = _connectedProperty.GetValue(P_0, null);
		if (value is bool)
		{
			return (bool)value;
		}
		return false;
	}

	private static void SendActiveZoneSnapshot(object P_0, int P_1)
	{
		byte[] array = new byte[1314];
		array[0] = 231;
		array[2] = 23;
		int[] array2 = _potionSlotField.GetValue(P_0) as int[];
		for (byte b = 0; b < 23; b++)
		{
			int num = 3 + b * 57;
			array[num] = (byte)(0x80u | b);
			object obj = null;
			if (array2 != null && b < array2.Length && array2[b] != 0)
			{
				try
				{
					obj = _activeZoneRecord.Invoke(P_0, new object[1] { b });
				}
				catch
				{
					obj = null;
				}
			}
			if (obj != null)
			{
				WriteRecord(array, num + 1, obj);
			}
		}
		_sendEncryptedFrame.Invoke(P_0, new object[1] { array });
	}

	private static void WriteRecord(byte[] P_0, int P_1, object P_2)
	{
		Type type = P_2.GetType();
		ushort num = CastU16(FieldValue(type, P_2, "ItemId"));
		byte b = CastByte(FieldValue(type, P_2, "Level"));
		uint num2 = CastU32(FieldValue(type, P_2, "Count"));
		uint num3 = CastU32(FieldValue(type, P_2, "Expiry"));
		uint num4 = CastU32(FieldValue(type, P_2, "PeriodStart"));
		bool flag = ValueIsTrue(FieldValue(type, P_2, "Posted"));
		ushort num5 = CastU16(FieldValue(type, P_2, "Appearance"));
		ushort[] array = FieldValue(type, P_2, "Sockets") as ushort[];
		object obj = FieldValue(type, P_2, "Grade");
		uint num6 = CastU32(FieldValue(type, P_2, "Serial"));
		uint num7 = CastU32(FieldValue(type, P_2, "DyeColor"));
		WriteU16(P_0, P_1, num);
		P_0[P_1 + 2] = b;
		WriteU32(P_0, P_1 + 3, num2);
		WriteU32(P_0, P_1 + 7, num3);
		P_0[P_1 + 11] = (flag ? ((byte)1) : ((byte)0));
		WriteU32(P_0, P_1 + 12, num6);
		if (array != null)
		{
			for (int i = 0; i < array.Length && i < 6; i++)
			{
				WriteU16(P_0, P_1 + 16 + i * 2, array[i]);
			}
		}
		byte b2 = 1;
		byte b3 = 0;
		byte[] array2 = null;
		if (obj != null)
		{
			Type type2 = obj.GetType();
			b2 = Math.Max(CastByte(FieldValue(type2, obj, "Grade")), (byte)1);
			b3 = CastByte(FieldValue(type2, obj, "Bless"));
			array2 = FieldValue(type2, obj, "Options") as byte[];
		}
		P_0[P_1 + 28] = b2;
		if (array2 != null)
		{
			for (int j = 0; j < array2.Length && j < 12; j++)
			{
				P_0[P_1 + 29 + j] = array2[j];
			}
		}
		WriteU16(P_0, P_1 + 45, num5);
		WriteU32(P_0, P_1 + 47, num7);
		if (num3 != 0)
		{
			WriteU32(P_0, P_1 + 51, num4);
		}
		P_0[P_1 + 55] = b3;
	}

	private static object FieldValue(Type P_0, object P_1, string P_2)
	{
		FieldInfo field = P_0.GetField(P_2, BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
		if (field != null)
		{
			return field.GetValue(P_1);
		}
		return P_0.GetProperty(P_2, BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic)?.GetValue(P_1);
	}

	private static bool ValueIsTrue(object P_0)
	{
		if (P_0 is bool)
		{
			return (bool)P_0;
		}
		return false;
	}

	private static byte CastByte(object P_0)
	{
		if (P_0 != null)
		{
			return Convert.ToByte(P_0);
		}
		return 0;
	}

	private static ushort CastU16(object P_0)
	{
		if (P_0 != null)
		{
			return Convert.ToUInt16(P_0);
		}
		return 0;
	}

	private static uint CastU32(object P_0)
	{
		if (P_0 != null)
		{
			return Convert.ToUInt32(P_0);
		}
		return 0u;
	}

	private static void WriteU16(byte[] P_0, int P_1, ushort P_2)
	{
		P_0[P_1] = (byte)P_2;
		P_0[P_1 + 1] = (byte)(P_2 >> 8);
	}

	private static void WriteU32(byte[] P_0, int P_1, uint P_2)
	{
		P_0[P_1] = (byte)P_2;
		P_0[P_1 + 1] = (byte)(P_2 >> 8);
		P_0[P_1 + 2] = (byte)(P_2 >> 16);
		P_0[P_1 + 3] = (byte)(P_2 >> 24);
	}

	private static void LogInfo(string P_0, object P_1)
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
						AssemblyName[] referencedAssemblies = typeof(LoginActiveSync925).Assembly.GetReferencedAssemblies();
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
					P_0,
					new object[1] { P_1 }
				};
				methodInfo.Invoke(null, parameters);
			}
		}
		catch
		{
		}
	}
}
