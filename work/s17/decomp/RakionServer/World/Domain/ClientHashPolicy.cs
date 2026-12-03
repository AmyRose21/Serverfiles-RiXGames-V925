using System;

namespace RakionServer.World.Domain;

public static class ClientHashPolicy
{
	public const byte FieldRequiredReason = 187;

	public const byte HashMismatchReason = 188;

	public static bool LoginAccepted(byte mode, string received, ClientHashSettings settings)
	{
		if (!settings.Enforced || mode == 4)
		{
			return true;
		}
		return Matches(mode, received, settings);
	}

	public static byte? FieldDisconnectReason(byte mode, bool inField, string received, ClientHashSettings settings)
	{
		bool flag = !settings.Enforced;
		if (!flag)
		{
			bool flag2 = (uint)(mode - 4) <= 1u;
			flag = flag2;
		}
		if (flag)
		{
			return null;
		}
		if (!inField)
		{
			return 187;
		}
		if (!Matches(mode, received, settings))
		{
			return 188;
		}
		return null;
	}

	public static bool IsMd5(string value)
	{
		if (value.Length != 32)
		{
			return false;
		}
		for (int i = 0; i < value.Length; i++)
		{
			if (!Uri.IsHexDigit(value[i]))
			{
				return false;
			}
		}
		return true;
	}

	private static bool Matches(byte mode, string received, ClientHashSettings settings)
	{
		string b = ((mode == 1) ? settings.Md5_2 : settings.Md5_1);
		return string.Equals(received, b, StringComparison.Ordinal);
	}
}
