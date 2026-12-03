using System;
using System.Collections.Generic;
using RakionServer.World.Domain;

namespace RakionServer.World.CharSelect;

public sealed record CharSummary
{
	public int CharacterId { get; init; }

	public string Name { get; init; } = "";


	public byte Slot { get; init; }

	public byte Auth { get; init; }

	public byte RankGrade { get; init; }

	public int TotalRank { get; init; }

	public int ClassRank { get; init; }

	public byte Class { get; init; }

	public byte Level { get; init; } = 1;


	public uint Exp { get; init; }

	public ushort LevelPoint { get; init; }

	public byte PotionSlots { get; init; } = 3;


	public uint Win { get; init; }

	public uint Lose { get; init; }

	public uint Draw { get; init; }

	public ushort[] Stats { get; init; } = new ushort[10];


	public uint StatExtensionExpiry { get; init; }

	public TimedEffects Effects { get; init; }

	public byte Advance { get; init; }

	public ushort StatBuff { get; init; }

	public uint StatBuffExpiry { get; init; }

	public ushort[] Equip { get; init; } = new ushort[7];


	public CharacterCompanionPreview? Companion { get; init; }

	public byte[] Enhance { get; init; } = new byte[7];


	public ushort[] Quickslot { get; init; } = new ushort[6];


	public IReadOnlyList<CharacterEquipmentItem> ActiveEquipment { get; init; } = Array.Empty<CharacterEquipmentItem>();


	public KillRanking Kills { get; init; }

	public byte[] StageRanks { get; init; } = Array.Empty<byte>();

}
