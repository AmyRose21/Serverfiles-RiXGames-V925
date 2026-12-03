using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public sealed class UserItem
{
	public int Id;

	public int UserId;

	public int CharacterId;

	public int ItemId;

	public int ItemSn;

	public byte SnType = 3;

	public byte Level = 1;

	public int LimitTime;

	public byte Slot = 1;

	public long Exp;

	public int Appearance;

	public uint DyeColor;

	public int PeriodStart;

	public bool Posted;

	public ushort[]? Sockets;

	public ItemGrade? Grade;
}
