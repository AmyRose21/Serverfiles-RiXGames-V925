using System.Globalization;

namespace RakionServer.World.Network;

public static class LoginAdditionalDelayPolicy
{
	public const int DefaultDelayMs = 500;

	public const int Disabled = -1;

	public const int MaxDelayMs = 30000;

	public static int Parse(string? raw)
	{
		if (string.IsNullOrWhiteSpace(raw))
		{
			return 500;
		}
		if (!int.TryParse(raw.Trim(), NumberStyles.Integer, CultureInfo.InvariantCulture, out var result))
		{
			return 500;
		}
		if (result < 0)
		{
			return -1;
		}
		if (result <= 30000)
		{
			return result;
		}
		return 30000;
	}
}
