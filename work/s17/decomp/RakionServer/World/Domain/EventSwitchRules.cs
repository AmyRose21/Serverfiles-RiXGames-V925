using System;
using System.Linq;
using System.Text;

namespace RakionServer.World.Domain;

public static class EventSwitchRules
{
	public const int ReferrerNameBytes = 18;

	public const int ReferrerNameMax = 12;

	public static string? Validate(EventSwitch config, string name)
	{
		foreach (ScheduleWindow window in config.Windows)
		{
			string text = EventScheduleRules.ValidateWindow(window, name);
			if (text != null)
			{
				return text;
			}
		}
		return null;
	}

	public static string? Validate(HotTimeConfig config)
	{
		if (config.Exp < 1.0 || config.Exp > 20.0 || double.IsNaN(config.Exp))
		{
			return $"hot time: 'exp' debe estar entre 1 y {20.0}";
		}
		if (config.Gold < 1.0 || config.Gold > 20.0 || double.IsNaN(config.Gold))
		{
			return $"hot time: 'oro' debe estar entre 1 y {20.0}";
		}
		return Validate(config.Switch, "hot time");
	}

	public static string? Validate(OnePlusOneConfig config)
	{
		if (!config.Items.Any((int id) => id <= 0))
		{
			return Validate(config.Switch, "1+1");
		}
		return "1+1: 'objetos' sólo admite ids positivos";
	}

	public static string? Validate(ReferrerConfig config)
	{
		int maxLevel = config.MaxLevel;
		if ((maxLevel < 0 || maxLevel > 99) ? true : false)
		{
			return "recomendador: 'nivelMaximo' debe estar entre 0 y 99";
		}
		if (config.NewcomerGifts.Concat(config.ReferrerGifts).Any((int id) => id <= 0))
		{
			return "recomendador: los regalos son ids positivos";
		}
		return Validate(config.Switch, "recomendador");
	}

	public static bool OnePlusOneApplies(OnePlusOneConfig config, int itemId, byte shop, byte type, byte enchantTarget)
	{
		if (config.Items.Count > 0 && !config.Items.Contains(itemId))
		{
			return false;
		}
		if (shop != 2)
		{
			return false;
		}
		if (type > 8)
		{
			switch (type)
			{
			case 10:
				return enchantTarget == 1;
			default:
				return false;
			case 17:
				break;
			}
		}
		return true;
	}

	public static string? ReferrerName(ReadOnlySpan<byte> payload)
	{
		if (payload.Length < 18)
		{
			return null;
		}
		ReadOnlySpan<byte> readOnlySpan = payload.Slice(0, 18);
		int num = readOnlySpan.IndexOf<byte>(0);
		if (num >= 0)
		{
			readOnlySpan = readOnlySpan.Slice(0, num);
		}
		return Encoding.Latin1.GetString(readOnlySpan).Trim();
	}

	public static byte? PreCheck(ReferrerConfig config, DateTime now, string name, string ownName, int ownLevel)
	{
		if (!config.Switch.IsOn(now))
		{
			return 2;
		}
		if (name.Length == 0)
		{
			return 3;
		}
		if (name.Length > 12)
		{
			return 1;
		}
		if (name.Equals(ownName, StringComparison.OrdinalIgnoreCase))
		{
			return 4;
		}
		if (config.MaxLevel > 0 && ownLevel > config.MaxLevel)
		{
			return 5;
		}
		return null;
	}
}
