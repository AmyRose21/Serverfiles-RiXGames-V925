using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public sealed class CharacterInfo
{
	public int Id;

	public int UserId;

	public string Name = "";

	public bool Used;

	public byte Auth;

	public byte Class;

	public byte Level = 1;

	public int Win;

	public int Lose;

	public int Draw;

	public int Exp;

	public ushort LevelPoint;

	public byte Slot;

	public byte PotionSlots = 3;

	public byte Hit1;

	public byte Hit2;

	public byte Hit3;

	public byte Hit4;

	public byte Chit;

	public byte Hp;

	public byte Ap;

	public byte AttackSpeed;

	public byte Speed;

	public byte Maxcp;

	public byte RankGrade;

	public int TotalRank;

	public int ClassRank;

	public uint StatExtensionExpiry;

	public TimedEffects Effects;

	public byte Advance;

	public ushort StatBuff;

	public uint StatBuffExpiry;
}
