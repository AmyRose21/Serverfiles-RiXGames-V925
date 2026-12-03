using RakionServer.World.Domain;

namespace RakionServer.World.Network;

internal static class RoomRuleOptions925
{
	public readonly record struct Options(byte Rounds, ushort DurationSec, byte FragLimit, byte Mode, byte Kind);

	public const byte KindBasic = 1;

	public const byte KindSuper = 2;

	public const byte KindFriendship = 3;

	public const int RoundsOffset = 252;

	public const int DurationOffset = 253;

	public const int FragOffset = 255;

	public const int ModeOffset = 256;

	public const int KindOffset = 257;

	public const int Length = 258;

	private const byte MaxRounds = 21;

	private const ushort MinDurationSec = 30;

	private const ushort MaxDurationSec = 3600;

	public static bool TryRead(byte[] wire, out Options options)
	{
		options = default(Options);
		if (wire.Length < 258)
		{
			return false;
		}
		options = new Options(wire[252], (ushort)(wire[253] | (wire[254] << 8)), wire[255], wire[256], wire[257]);
		return true;
	}

	public static Options Current(Field field)
	{
		return new Options(field.MaxRounds, field.RoundDurationSec, field.FragLimit, field.Mode, field.LevelRangeCode);
	}

	public static Options Sanitize(Options requested, Options current, bool superAllowed)
	{
		byte rounds = requested.Rounds;
		byte rounds2 = ((rounds >= 1 && rounds <= 21) ? requested.Rounds : current.Rounds);
		ushort durationSec = requested.DurationSec;
		ushort durationSec2 = ((durationSec >= 30 && durationSec <= 3600) ? requested.DurationSec : current.DurationSec);
		byte fragLimit = requested.FragLimit;
		rounds = requested.Mode;
		return new Options(rounds2, durationSec2, fragLimit, (rounds >= 1 && rounds <= 4) ? requested.Mode : current.Mode, SanitizeKind(requested.Kind, current.Kind, superAllowed));
	}

	public static bool SuperAllowed(bool eventActive, bool powerUser)
	{
		return eventActive || powerUser;
	}

	public static byte SanitizeKind(byte requested, byte current, bool superAllowed)
	{
		if (requested == 2)
		{
			if (!superAllowed)
			{
				if (current != 2)
				{
					return current;
				}
				return 1;
			}
			return requested;
		}
		if (requested > 3)
		{
			return current;
		}
		return requested;
	}

	public static void Apply(Field field, Options options)
	{
		field.MaxRounds = options.Rounds;
		field.RoundDurationSec = options.DurationSec;
		field.FragLimit = options.FragLimit;
		field.Mode = options.Mode;
		field.LevelRangeCode = options.Kind;
	}

	public static void WriteWire(byte[] wire, Options options)
	{
		if (wire.Length >= 258)
		{
			wire[252] = options.Rounds;
			wire[253] = (byte)options.DurationSec;
			wire[254] = (byte)(options.DurationSec >> 8);
			wire[255] = options.FragLimit;
			wire[256] = options.Mode;
			wire[257] = options.Kind;
		}
	}

	public static void WriteKind(byte[]? record, byte[] wire, byte kind)
	{
		if (wire.Length >= 258)
		{
			wire[257] = kind;
		}
		if (record != null && record.Length > 260)
		{
			record[260] = kind;
		}
	}

	public static void MergeInto(byte[]? record, Options options)
	{
		if (record != null && record.Length > 260)
		{
			record[253] = options.Mode;
			record[254] = options.Rounds;
			record[255] = (byte)options.DurationSec;
			record[256] = (byte)(options.DurationSec >> 8);
			record[257] = options.FragLimit;
			record[260] = options.Kind;
		}
	}
}
