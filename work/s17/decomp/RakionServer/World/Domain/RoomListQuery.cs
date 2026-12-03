namespace RakionServer.World.Domain;

public readonly record struct RoomListQuery(byte MaxCount, ushort Cursor, bool Forward, byte ModeMask, bool IncludeUnavailable)
{
	public static RoomListQuery DefaultAvailable => new RoomListQuery(10, 0, Forward: true, 31, IncludeUnavailable: false);

	public static RoomListQuery FromRequest(byte maxCount, ushort cursor, bool forward, byte modeMask, bool includeUnavailable)
	{
		return new RoomListQuery((maxCount == 0) ? DefaultAvailable.MaxCount : maxCount, cursor, forward, modeMask, includeUnavailable);
	}

	public bool IncludesMode(byte mode)
	{
		if (mode != 9)
		{
			if (mode < 5)
			{
				return (ModeMask & (1 << (int)mode)) != 0;
			}
			return false;
		}
		return ModeMask != 0;
	}

	public bool Includes(RoomListSnapshot room, byte characterLevel)
	{
		if (room.FieldId != 0 && IncludesMode(room.Mode))
		{
			if (!IncludeUnavailable)
			{
				return IsAvailableTo(room, characterLevel);
			}
			return true;
		}
		return false;
	}

	public static bool IsAvailableTo(RoomListSnapshot room, byte characterLevel)
	{
		if (room.PlayerCount < room.MaxPlayers && characterLevel >= room.MinLevel && characterLevel <= room.MaxLevel)
		{
			if (room.Mode == 0)
			{
				return !room.InGame;
			}
			return true;
		}
		return false;
	}
}
