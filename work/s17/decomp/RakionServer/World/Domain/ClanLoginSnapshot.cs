using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record ClanLoginSnapshot
{
	public static ClanLoginSnapshot Empty { get; } = new ClanLoginSnapshot();


	public int Id { get; init; }

	public byte Grade { get; init; }

	public string Name { get; init; } = "";


	public uint Rank { get; init; }

	public ushort Members { get; init; }

	public uint Point { get; init; }

	public uint MemberPoint { get; init; }

	public uint MemberRank { get; init; }

	public string MasterCharacterName { get; init; } = "";


	public string TreeUpperAccount { get; init; } = "";


	public string TreeUpperCharacter { get; init; } = "";


	public byte TreeRank { get; init; }

	public uint Win { get; init; }

	public uint Lose { get; init; }

	public uint Draw { get; init; }

	public uint Exp { get; init; }

	public ClanEmblem Emblem { get; init; }

	public IReadOnlyList<ClanTreeChild> Children { get; init; } = Array.Empty<ClanTreeChild>();


	[CompilerGenerated]
	private ClanLoginSnapshot(ClanLoginSnapshot original)
	{
		Id = original.Id;
		Grade = original.Grade;
		Name = original.Name;
		Rank = original.Rank;
		Members = original.Members;
		Point = original.Point;
		MemberPoint = original.MemberPoint;
		MemberRank = original.MemberRank;
		MasterCharacterName = original.MasterCharacterName;
		TreeUpperAccount = original.TreeUpperAccount;
		TreeUpperCharacter = original.TreeUpperCharacter;
		TreeRank = original.TreeRank;
		Win = original.Win;
		Lose = original.Lose;
		Draw = original.Draw;
		Exp = original.Exp;
		Emblem = original.Emblem;
		Children = original.Children;
	}

	public ClanLoginSnapshot()
	{
	}
}
