using System.Net;

namespace RakionServer.World.Domain;

public readonly record struct RoomListSnapshot(ushort FieldId, bool HasPassword, bool InGame, byte MapId, byte Mode, byte MinLevel, byte MaxLevel, byte LevelRangeCode, byte Round, byte MaxRounds, byte PlayerCount, byte MaxPlayers, int MasterUserId, ushort MasterSeat, string Name, ushort Marker, byte GameType = 0, IPEndPoint? MasterObserved = null, IPEndPoint? MasterAdvertised = null, bool ClanWar = false, bool MasterPowerUser = false);
