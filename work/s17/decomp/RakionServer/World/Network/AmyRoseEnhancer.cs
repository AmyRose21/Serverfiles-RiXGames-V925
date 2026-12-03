using System;
using System.Buffers.Binary;
using System.Collections.Concurrent;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Network;

public static class AmyRoseEnhancer
{
	internal sealed class EnhancerSettings
	{
		public readonly bool GripEnabled;

		public readonly string GripCharacterName;

		public readonly float GripDistanceMultiplier;

		public readonly float GripFanCosine;

		public readonly bool BeadEnabled;

		public readonly string BeadCharacterName;

		public readonly bool BeadRequireDirection;

		public readonly int BeadAliveMs;

		public readonly float BeadDamageFactor;

		public readonly float BeadReflectPercent;

		public readonly int BeadReflectWindowMs;

		public readonly int BeadOthersParryLimitMs;

		public EnhancerSettings(bool P_0, string P_1, float P_2, float P_3, bool P_4, string P_5, bool P_6, int P_7, float P_8, float P_9, int P_10, int P_11)
		{
			GripEnabled = P_0;
			GripCharacterName = P_1;
			GripDistanceMultiplier = P_2;
			GripFanCosine = P_3;
			BeadEnabled = P_4;
			BeadCharacterName = P_5;
			BeadRequireDirection = P_6;
			BeadAliveMs = P_7;
			BeadDamageFactor = P_8;
			BeadReflectPercent = P_9;
			BeadReflectWindowMs = P_10;
			BeadOthersParryLimitMs = P_11;
		}
	}

	private const ushort EntityEventType = default(ushort);

	private const uint RequestHoldAttackEventId = default(uint);

	private const uint PlayerDamageEventId = default(uint);

	private const int GripPayloadLength = default(int);

	private const int PlayerDamagePayloadLength = default(int);

	private const uint EBeadEventId = default(uint);

	private const uint ESpawnBeadEventId = default(uint);

	private const uint DefangedEventId = default(uint);

	private const ushort MoveType = default(ushort);

	private const ushort SyncType = default(ushort);

	private const ushort AnimationType = default(ushort);

	private const byte GuardPlain = default(byte);

	private const byte GuardMax = default(byte);

	private static volatile EnhancerSettings _settings;

	private static readonly ConcurrentDictionary<(int, byte), string> _seatNames = new ConcurrentDictionary<(int, byte), string>();

	private static readonly ConcurrentDictionary<(int, byte), byte> _lastAnim = new ConcurrentDictionary<(int, byte), byte>();

	private static readonly ConcurrentDictionary<(int, byte), long> _lastSeen = new ConcurrentDictionary<(int, byte), long>();

	private static readonly ConcurrentDictionary<(int, byte), long> _reflectUntil = new ConcurrentDictionary<(int, byte), long>();

	private static readonly ConcurrentDictionary<(int, byte), long> _guardArmedAt = new ConcurrentDictionary<(int, byte), long>();

	private static Type _sessionType;

	private static PropertyInfo _charNameProp;

	private static FieldInfo _charNameField;

	private static PropertyInfo _seatProp;

	private static FieldInfo _seatField;

	private static PropertyInfo _fieldIdProp;

	private static FieldInfo _fieldIdField;

	private static PropertyInfo _usesTunnelingProp;

	private static FieldInfo _usesTunnelingField;

	private static MethodInfo _sendMessageMethod;

	[SpecialName]
	private static EnhancerSettings get_Current()
	{
		EnhancerSettings enhancerSettings = _settings;
		if (enhancerSettings == null)
		{
			enhancerSettings = (_settings = LoadSettings());
		}
		return enhancerSettings;
	}

	internal static EnhancerSettings LoadSettings()
	{
		bool flag = true;
		string text = "AmyRose";
		float num = 1.5f;
		float num2 = 0f;
		bool flag2 = true;
		string text2 = "AmyRose";
		bool flag3 = true;
		int num3 = 2000;
		float num4 = 0.25f;
		float num5 = 100f;
		int num6 = 30000;
		int num7 = 200;
		try
		{
			string text3 = ResolveIniPath();
			if (text3 != null && File.Exists(text3))
			{
				string a = "";
				bool flag4 = false;
				bool flag5 = false;
				bool flag6 = false;
				bool flag7 = false;
				bool flag8 = false;
				bool flag9 = false;
				bool flag10 = false;
				bool flag11 = false;
				bool flag12 = false;
				bool flag13 = false;
				bool flag14 = false;
				bool flag15 = false;
				string[] array = File.ReadAllLines(text3);
				for (int i = 0; i < array.Length; i++)
				{
					string text4 = array[i].Trim();
					if (text4.Length == 0)
					{
						continue;
					}
					switch (text4[0])
					{
					case '[':
					{
						int num8 = text4.IndexOf(']');
						a = ((num8 <= 1) ? "" : text4.Substring(1, num8 - 1).Trim());
						continue;
					}
					case '#':
					case ';':
						continue;
					}
					int num9 = text4.IndexOf('=');
					if (num9 <= 0)
					{
						continue;
					}
					string a2 = text4.Substring(0, num9).Trim();
					string text5 = text4.Substring(num9 + 1).Trim();
					bool flag16 = string.Equals(a, "AmyRoseGrip", StringComparison.OrdinalIgnoreCase);
					bool flag17 = string.Equals(a, "AmyRoseBead", StringComparison.OrdinalIgnoreCase);
					if (flag16)
					{
						if (!flag4 && string.Equals(a2, "Enabled", StringComparison.OrdinalIgnoreCase))
						{
							flag4 = true;
							flag = ParseBool(text5);
						}
						else if (!flag5 && string.Equals(a2, "CharacterName", StringComparison.OrdinalIgnoreCase) && text5.Length > 0)
						{
							flag5 = true;
							text = text5;
						}
						else if (!flag6 && string.Equals(a2, "DistanceMultiplier", StringComparison.OrdinalIgnoreCase))
						{
							float num10 = ParseFloat(text5, 1.5f);
							if (num10 >= 0.1f && num10 <= 100f)
							{
								flag6 = true;
								num = num10;
							}
						}
						else if (!flag7 && string.Equals(a2, "FanCosine", StringComparison.OrdinalIgnoreCase))
						{
							float num11 = ParseFloat(text5, 0f);
							if (num11 >= -1f && num11 <= 1f)
							{
								flag7 = true;
								num2 = num11;
							}
						}
						continue;
					}
					if (!flag17)
					{
						continue;
					}
					int result3;
					if (!flag8 && string.Equals(a2, "Enabled", StringComparison.OrdinalIgnoreCase))
					{
						flag8 = true;
						flag2 = ParseBool(text5);
					}
					else if (!flag9 && string.Equals(a2, "CharacterName", StringComparison.OrdinalIgnoreCase) && text5.Length > 0)
					{
						flag9 = true;
						text2 = text5;
					}
					else if (!flag11 && string.Equals(a2, "RequireDirection", StringComparison.OrdinalIgnoreCase))
					{
						flag11 = true;
						flag3 = ParseBool(text5);
					}
					else if (!flag12 && string.Equals(a2, "AliveMs", StringComparison.OrdinalIgnoreCase))
					{
						if (int.TryParse(text5, NumberStyles.Integer, CultureInfo.InvariantCulture, out var result) && result >= 0 && result <= 600000)
						{
							flag12 = true;
							num3 = result;
						}
					}
					else if (!flag10 && string.Equals(a2, "DamageFactor", StringComparison.OrdinalIgnoreCase))
					{
						float num12 = ParseFloat(text5, 0.25f);
						if (num12 >= 0f && num12 <= 1f)
						{
							flag10 = true;
							num4 = num12;
						}
					}
					else if (!flag13 && string.Equals(a2, "ReflectPercent", StringComparison.OrdinalIgnoreCase))
					{
						float num13 = ParseFloat(text5, 100f);
						if (num13 >= 0f && num13 <= 1000f)
						{
							flag13 = true;
							num5 = num13;
						}
					}
					else if (!flag14 && string.Equals(a2, "ReflectWindowMs", StringComparison.OrdinalIgnoreCase))
					{
						if (int.TryParse(text5, NumberStyles.Integer, CultureInfo.InvariantCulture, out var result2) && result2 >= 0 && result2 <= 600000)
						{
							flag14 = true;
							num6 = result2;
						}
					}
					else if (!flag15 && string.Equals(a2, "OthersParryLimitMs", StringComparison.OrdinalIgnoreCase) && int.TryParse(text5, NumberStyles.Integer, CultureInfo.InvariantCulture, out result3) && result3 >= -1 && result3 <= 600000)
					{
						flag15 = true;
						num7 = result3;
					}
				}
			}
		}
		catch
		{
		}
		return new EnhancerSettings(flag, text, num, num2, flag2, text2, flag3, num3, num4, num5, num6, num7);
	}

	internal static string ResolveIniPath()
	{
		try
		{
			string environmentVariable = Environment.GetEnvironmentVariable("RAKION_WORLD_INI");
			if (!string.IsNullOrEmpty(environmentVariable) && File.Exists(environmentVariable))
			{
				return environmentVariable;
			}
			string currentDirectory = Environment.CurrentDirectory;
			string text = null;
			try
			{
				string location = Assembly.GetExecutingAssembly().Location;
				if (!string.IsNullOrEmpty(location))
				{
					text = Path.GetDirectoryName(location);
				}
			}
			catch
			{
				text = null;
			}
			string text2 = Path.Combine(currentDirectory, "worldserver.ini");
			if (File.Exists(text2))
			{
				return text2;
			}
			string text3 = Path.Combine(currentDirectory, "config", "worldserver.ini");
			if (File.Exists(text3))
			{
				return text3;
			}
			if (text != null)
			{
				string text4 = Path.Combine(text, "worldserver.ini");
				if (File.Exists(text4))
				{
					return text4;
				}
				string text5 = Path.Combine(text, "..", "..", "config", "worldserver.ini");
				if (File.Exists(text5))
				{
					return text5;
				}
			}
		}
		catch
		{
		}
		return null;
	}

	private static bool ParseBool(string P_0)
	{
		if (!(P_0 == "0"))
		{
			return !string.Equals(P_0, "false", StringComparison.OrdinalIgnoreCase);
		}
		return false;
	}

	private static float ParseFloat(string P_0, float P_1)
	{
		if (!float.TryParse(P_0, NumberStyles.Float, CultureInfo.InvariantCulture, out var result))
		{
			return P_1;
		}
		return result;
	}

	public static byte[] Apply(object P_0, byte[] P_1)
	{
		try
		{
			if (P_1 == null || P_0 == null || P_1.Length < 8)
			{
				return P_1;
			}
			EnhancerSettings current = get_Current();
			if (!current.GripEnabled && !current.BeadEnabled)
			{
				return P_1;
			}
			string text = default(string);
			byte b = default(byte);
			int num = default(int);
			ResolveSession(P_0, ref text, ref b, ref num);
			if (current.BeadEnabled && text.Length > 0 && num >= 0)
			{
				(int, byte) key = (num, b);
				if (!_seatNames.TryGetValue(key, out var value) || !string.Equals(value, text, StringComparison.OrdinalIgnoreCase))
				{
					_seatNames[key] = text;
				}
				TrackAnimations(P_1, num, b, Environment.TickCount64);
			}
			if (current.BeadEnabled && current.BeadOthersParryLimitMs >= 0)
			{
				P_1 = RewriteBeadGate(P_1, current, text, num, b);
			}
			if (current.GripEnabled && text.Length > 0 && string.Equals(text, current.GripCharacterName, StringComparison.OrdinalIgnoreCase))
			{
				P_1 = RewriteGrip(P_1, current);
			}
			if (current.BeadEnabled)
			{
				P_1 = RewriteDamage(P_1, current, P_0, num, b);
			}
			return P_1;
		}
		catch
		{
			return P_1;
		}
	}

	private static void ResolveSession(object P_0, ref string P_1, ref byte P_2, ref int P_3)
	{
		P_1 = "";
		P_2 = 20;
		P_3 = -1;
		try
		{
			Type type = P_0.GetType();
			if (_sessionType != type)
			{
				_charNameProp = type.GetProperty("CharName");
				_charNameField = type.GetField("CharName");
				_seatProp = type.GetProperty("FieldSeat");
				_seatField = type.GetField("FieldSeat");
				_fieldIdProp = type.GetProperty("FieldId");
				_fieldIdField = type.GetField("FieldId");
				_usesTunnelingProp = type.GetProperty("UsesTunneling");
				_usesTunnelingField = type.GetField("UsesTunneling");
				_sendMessageMethod = type.GetMethod("SendMessage", new Type[2]
				{
					typeof(ushort),
					typeof(byte[])
				});
				_sessionType = type;
			}
			if (_charNameProp != null)
			{
				object value = _charNameProp.GetValue(P_0, null);
				if (value is string)
				{
					P_1 = (string)value;
				}
			}
			else if (_charNameField != null)
			{
				object value = _charNameField.GetValue(P_0);
				if (value is string)
				{
					P_1 = (string)value;
				}
			}
			if (_seatProp != null)
			{
				object value = _seatProp.GetValue(P_0, null);
				if (value is byte)
				{
					P_2 = (byte)value;
				}
			}
			else if (_seatField != null)
			{
				object value = _seatField.GetValue(P_0);
				if (value is byte)
				{
					P_2 = (byte)value;
				}
			}
			if (_fieldIdProp != null)
			{
				object value = _fieldIdProp.GetValue(P_0, null);
				if (value is int)
				{
					P_3 = (int)value;
				}
			}
			else if (_fieldIdField != null)
			{
				object value = _fieldIdField.GetValue(P_0);
				if (value is int)
				{
					P_3 = (int)value;
				}
			}
		}
		catch
		{
			P_1 = "";
			P_2 = 20;
			P_3 = -1;
		}
	}

	internal static void TrackAnimations(byte[] P_0, int P_1, byte P_2, long P_3)
	{
		try
		{
			if (P_1 < 0)
			{
				return;
			}
			int num = P_0.Length;
			if (num < 5)
			{
				return;
			}
			ushort num2 = ReadU16(P_0, 0);
			byte b = byte.MaxValue;
			byte b2 = 0;
			bool flag = false;
			if (num2 == 785 && (num == 10 || num == 12))
			{
				b = P_0[8];
				b2 = P_0[9];
				flag = true;
			}
			else if (num2 == 785 && (num == 5 || num == 7))
			{
				b = P_0[3];
				b2 = P_0[4];
				flag = true;
			}
			else if (num2 == 783 && num == 14)
			{
				b2 = P_0[10];
			}
			else if (num2 == 783 && num == 9)
			{
				b2 = P_0[5];
			}
			else if ((num2 != 778 || num != 26) && (num2 != 778 || num != 21))
			{
				return;
			}
			(int, byte) key = (P_1, P_2);
			_lastSeen[key] = P_3;
			if (flag)
			{
				long value;
				switch (b)
				{
				case 0:
				{
					byte value2;
					bool flag2 = _lastAnim.TryGetValue(key, out value2) && value2 >= 17 && value2 <= 26;
					bool num3 = b2 >= 17 && b2 <= 26;
					_lastAnim[key] = b2;
					if (!num3)
					{
						_reflectUntil.TryRemove(key, out value);
					}
					else if (!flag2)
					{
						_guardArmedAt[key] = P_3;
					}
					break;
				}
				case 1:
					_lastAnim[key] = 0;
					_reflectUntil.TryRemove(key, out value);
					break;
				}
			}
			else if (b2 >= 17 && b2 <= 26)
			{
				byte value3;
				bool num4 = _lastAnim.TryGetValue(key, out value3) && value3 >= 17 && value3 <= 26;
				_lastAnim[key] = b2;
				if (!num4)
				{
					_guardArmedAt[key] = P_3;
				}
			}
		}
		catch
		{
		}
	}

	internal static bool ParryActive(EnhancerSettings P_0, int P_1, byte P_2, long P_3)
	{
		try
		{
			(int, byte) key = (P_1, P_2);
			if (!_lastAnim.TryGetValue(key, out var value) || value == 0)
			{
				return false;
			}
			bool flag = value >= 17 && value <= 26;
			if (P_0.BeadRequireDirection && value == 17)
			{
				flag = false;
			}
			if (!flag)
			{
				return false;
			}
			if (!_lastSeen.TryGetValue(key, out var value2))
			{
				value2 = 0L;
			}
			long num = P_3 - value2;
			return num >= 0 && num <= P_0.BeadAliveMs;
		}
		catch
		{
			return false;
		}
	}

	internal static byte[] RewriteGrip(byte[] P_0, EnhancerSettings P_1)
	{
		bool flag = P_0.Length >= 35 && ReadU16(P_0, 0) == 33548 && ReadU32(P_0, 11) == 26279945 && ReadU32(P_0, 15) == 16;
		bool flag2 = false;
		if (!flag)
		{
			flag2 = P_0.Length >= 30 && ReadU16(P_0, 0) == 33548 && ReadU32(P_0, 6) == 26279945 && ReadU32(P_0, 10) == 16;
		}
		if (!flag && !flag2)
		{
			return P_0;
		}
		int num = (flag ? 19 : 14);
		byte[] array = (byte[])P_0.Clone();
		float num2 = ReadF32(array, num + 8);
		if (float.IsFinite(num2) && num2 > 0f)
		{
			float num3 = num2 * P_1.GripDistanceMultiplier;
			if (float.IsFinite(num3) && num3 > 0f)
			{
				WriteF32(array, num + 8, num3);
			}
		}
		if (float.IsFinite(P_1.GripFanCosine))
		{
			WriteF32(array, num + 12, P_1.GripFanCosine);
		}
		return array;
	}

	internal static byte[] RewriteBeadGate(byte[] P_0, EnhancerSettings P_1, string P_2, int P_3, byte P_4)
	{
		bool flag = P_0.Length >= 19 && ReadU16(P_0, 0) == 33548 && (ReadU32(P_0, 11) == 26869785 || ReadU32(P_0, 11) == 26869786) && ReadU32(P_0, 15) == 0;
		bool flag2 = false;
		if (!flag)
		{
			flag2 = P_0.Length >= 14 && ReadU16(P_0, 0) == 33548 && (ReadU32(P_0, 6) == 26869785 || ReadU32(P_0, 6) == 26869786) && ReadU32(P_0, 10) == 0;
		}
		if (!flag && !flag2)
		{
			return P_0;
		}
		if (P_2.Length > 0 && string.Equals(P_2, P_1.BeadCharacterName, StringComparison.OrdinalIgnoreCase))
		{
			return P_0;
		}
		if (P_1.BeadOthersParryLimitMs == 0)
		{
			return Defang(P_0, flag);
		}
		if (P_3 < 0)
		{
			return Defang(P_0, flag);
		}
		(int, byte) key = (P_3, P_4);
		if (!_guardArmedAt.TryGetValue(key, out var value))
		{
			return Defang(P_0, flag);
		}
		long num = Environment.TickCount64 - value;
		if (num >= 0 && num <= P_1.BeadOthersParryLimitMs)
		{
			return P_0;
		}
		return Defang(P_0, flag);
	}

	private static byte[] Defang(byte[] P_0, bool P_1)
	{
		byte[] obj = (byte[])P_0.Clone();
		WriteU32(obj, P_1 ? 11 : 6, uint.MaxValue);
		return obj;
	}

	internal static byte[] RewriteDamage(byte[] P_0, EnhancerSettings P_1, object P_2, int P_3, byte P_4)
	{
		bool flag = P_0.Length >= 59 && ReadU16(P_0, 0) == 33548 && ReadU32(P_0, 11) == 26279947 && ReadU32(P_0, 15) == 40;
		bool flag2 = false;
		if (!flag)
		{
			flag2 = P_0.Length >= 54 && ReadU16(P_0, 0) == 33548 && ReadU32(P_0, 6) == 26279947 && ReadU32(P_0, 10) == 40;
		}
		if (!flag && !flag2)
		{
			return P_0;
		}
		int num = (flag ? 19 : 14);
		byte b = (flag ? P_0[9] : P_0[4]);
		uint num2 = ReadU32(P_0, num);
		if (num2 > 255 || (byte)num2 != b)
		{
			return P_0;
		}
		if (P_3 < 0)
		{
			return P_0;
		}
		if (!_seatNames.TryGetValue((P_3, b), out var value))
		{
			return P_0;
		}
		if (!string.Equals(value, P_1.BeadCharacterName, StringComparison.OrdinalIgnoreCase))
		{
			return P_0;
		}
		if (!ParryActive(P_1, P_3, b, Environment.TickCount64))
		{
			return P_0;
		}
		if (P_1.BeadReflectWindowMs > 0)
		{
			(int, byte) key = (P_3, b);
			long tickCount = Environment.TickCount64;
			if (_reflectUntil.TryGetValue(key, out var value2))
			{
				if (value2 < tickCount)
				{
					return P_0;
				}
			}
			else
			{
				_reflectUntil[key] = tickCount + P_1.BeadReflectWindowMs;
			}
		}
		float num3 = ReadF32(P_0, num + 8);
		float num4 = ReadF32(P_0, num + 12);
		bool flag3 = P_1.BeadDamageFactor < 1f && (float.IsFinite(num3) || float.IsFinite(num4));
		bool flag4 = P_1.BeadReflectPercent > 0f && P_4 != b;
		if (!flag3 && !flag4)
		{
			return P_0;
		}
		byte[] result = P_0;
		if (flag3)
		{
			byte[] array = (byte[])P_0.Clone();
			if (float.IsFinite(num3))
			{
				WriteF32(array, num + 8, num3 * P_1.BeadDamageFactor);
			}
			if (float.IsFinite(num4))
			{
				WriteF32(array, num + 12, num4 * P_1.BeadDamageFactor);
			}
			result = array;
		}
		if (flag4)
		{
			SendReflect(P_2, P_0, flag, b, P_4, num3, num4, P_1.BeadReflectPercent);
		}
		return result;
	}

	private static void SendReflect(object P_0, byte[] P_1, bool P_2, byte P_3, byte P_4, float P_5, float P_6, float P_7)
	{
		try
		{
			if (SessionUsesTunneling(P_0))
			{
				byte[] array = BuildReflectFrame(P_1, P_2, P_3, P_4, P_5, P_6, P_7);
				if (array != null && _sendMessageMethod != null)
				{
					_sendMessageMethod.Invoke(P_0, new object[2]
					{
						(ushort)87,
						array
					});
				}
			}
		}
		catch
		{
		}
	}

	internal static byte[] BuildReflectFrame(byte[] P_0, bool P_1, byte P_2, byte P_3, float P_4, float P_5, float P_6)
	{
		float num = ((float.IsFinite(P_4) && P_4 > 0f) ? (P_4 * P_6 / 100f) : 0f);
		float num2 = ((float.IsFinite(P_5) && P_5 > 0f) ? (P_5 * P_6 / 100f) : 0f);
		if (num <= 0f && num2 <= 0f)
		{
			return null;
		}
		byte[] array = (byte[])P_0.Clone();
		if (P_1)
		{
			array[6] = P_2;
			array[7] = P_2;
			array[9] = P_3;
			array[10] = P_2;
			WriteU32(array, 19, P_3);
			WriteF32(array, 27, num);
			WriteF32(array, 31, num2);
			byte[] array2 = new byte[array.Length - 5];
			Buffer.BlockCopy(array, 0, array2, 0, 2);
			Buffer.BlockCopy(array, 7, array2, 2, array.Length - 7);
			return Frame(array2);
		}
		array[2] = P_2;
		array[4] = P_3;
		array[5] = P_2;
		WriteU32(array, 14, P_3);
		WriteF32(array, 22, num);
		WriteF32(array, 26, num2);
		return Frame(array);
	}

	private static byte[] Frame(byte[] P_0)
	{
		byte[] array = new byte[2 + P_0.Length];
		WriteU16(array, 0, (ushort)P_0.Length);
		Buffer.BlockCopy(P_0, 0, array, 2, P_0.Length);
		return array;
	}

	private static bool SessionUsesTunneling(object P_0)
	{
		try
		{
			if (_usesTunnelingProp != null && _usesTunnelingProp.GetValue(P_0, null) is bool result)
			{
				return result;
			}
			if (_usesTunnelingField != null && _usesTunnelingField.GetValue(P_0) is bool result2)
			{
				return result2;
			}
		}
		catch
		{
		}
		return false;
	}

	private static ushort ReadU16(byte[] P_0, int P_1)
	{
		return BinaryPrimitives.ReadUInt16LittleEndian(P_0.AsSpan(P_1));
	}

	private static uint ReadU32(byte[] P_0, int P_1)
	{
		return BinaryPrimitives.ReadUInt32LittleEndian(P_0.AsSpan(P_1));
	}

	private static void WriteU16(byte[] P_0, int P_1, ushort P_2)
	{
		BinaryPrimitives.WriteUInt16LittleEndian(P_0.AsSpan(P_1), P_2);
	}

	private static void WriteU32(byte[] P_0, int P_1, uint P_2)
	{
		BinaryPrimitives.WriteUInt32LittleEndian(P_0.AsSpan(P_1), P_2);
	}

	private static float ReadF32(byte[] P_0, int P_1)
	{
		return BitConverter.Int32BitsToSingle(BinaryPrimitives.ReadInt32LittleEndian(P_0.AsSpan(P_1)));
	}

	private static void WriteF32(byte[] P_0, int P_1, float P_2)
	{
		BinaryPrimitives.WriteInt32LittleEndian(P_0.AsSpan(P_1), BitConverter.SingleToInt32Bits(P_2));
	}
}
