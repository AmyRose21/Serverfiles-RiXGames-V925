using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class CharacterPresenceRules
{
	public static bool HasSelectedCharacter(CharacterPresenceSnapshot presence)
	{
		if (presence.GameInfoId > 0)
		{
			return presence.CharacterId > 0;
		}
		return false;
	}

	public static T? FindTarget<T>(IEnumerable<T> candidates, string characterName, Func<T, CharacterPresenceSnapshot> snapshot) where T : class
	{
		foreach (T candidate in candidates)
		{
			CharacterPresenceSnapshot presence = snapshot(candidate);
			if (IsEligibleTarget(presence) && string.Equals(presence.CharacterName, characterName, StringComparison.Ordinal))
			{
				return candidate;
			}
		}
		return null;
	}

	public static bool TryGetLocation(CharacterPresenceSnapshot presence, out WorldLocation location)
	{
		if (presence.Status == 2)
		{
			location = new WorldLocation(0, (byte)presence.ChannelId);
			return true;
		}
		if (presence.Status == 3)
		{
			location = new WorldLocation(1, (ushort)presence.FieldId);
			return true;
		}
		location = default(WorldLocation);
		return false;
	}

	private static bool IsEligibleTarget(CharacterPresenceSnapshot presence)
	{
		if (presence.Status != 0 && HasSelectedCharacter(presence))
		{
			return presence.SubStatus != 1;
		}
		return false;
	}
}
