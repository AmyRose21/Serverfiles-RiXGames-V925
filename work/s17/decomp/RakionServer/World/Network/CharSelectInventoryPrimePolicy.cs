namespace RakionServer.World.Network;

public static class CharSelectInventoryPrimePolicy
{
	public const int DefaultDelayMs = 1200;

	public const int Disabled = -1;

	public const int MaxDelayMs = 30000;

	public static int ParseDelay(string? raw)
	{
		return -1;
	}

	public static bool AcceptsInterfaceNotice(bool primed, int activeCharId, bool inField, byte status)
	{
		if (primed && activeCharId <= 0 && !inField)
		{
			return status == 2;
		}
		return false;
	}

	public static bool AllowsPaint(bool primed, bool panelClosed, int activeCharId, bool inField)
	{
		if (primed && !panelClosed && activeCharId <= 0)
		{
			return !inField;
		}
		return false;
	}

	public static bool AllowsPanelClose(bool primed, int activeCharId, bool inField)
	{
		if (primed && activeCharId <= 0)
		{
			return !inField;
		}
		return false;
	}

	public static bool AllowsFieldListPoll(bool primed, int activeCharId, bool inField)
	{
		if (primed && activeCharId <= 0)
		{
			return !inField;
		}
		return false;
	}
}
