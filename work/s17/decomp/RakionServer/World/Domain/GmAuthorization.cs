using System;

namespace RakionServer.World.Domain;

public static class GmAuthorization
{
	public static bool IsAllowed(int authority, bool enabled, GmPermission permission)
	{
		if (!enabled || !Enum.IsDefined(permission))
		{
			return false;
		}
		switch (permission)
		{
		case GmPermission.VariablesRead:
		case GmPermission.QueryEntry:
			return authority >= 1;
		case GmPermission.VariablesWrite:
			return authority >= 2;
		case GmPermission.ServerLock:
		case GmPermission.ClientHashWrite:
			return authority >= 3;
		default:
			return false;
		}
	}

	public static byte LobbyStatus(int authority, bool enabled, bool specialChannel)
	{
		if (!specialChannel || !IsAllowed(authority, enabled, GmPermission.VariablesRead))
		{
			return 4;
		}
		return 5;
	}
}
