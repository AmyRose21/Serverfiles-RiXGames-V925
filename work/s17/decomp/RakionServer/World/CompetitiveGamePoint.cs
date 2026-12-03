using System.Collections.Generic;
using RakionServer.World.Database;
using RakionServer.World.Domain;

namespace RakionServer.World;

public sealed record CompetitiveGamePoint(GamePointIdentity Identity, GamePointTarget Target, GamePointAward Award, IReadOnlyList<uint> CellExp)
{
	public Field Field => Target.Field;

	public PlayerRec Player => Target.Player;

	public byte Seat => Target.Seat;

	public uint Exp => Award.Exp;

	public uint Gold => Award.Gold;
}
