using System;
using System.Collections.Generic;
using RakionServer.World.Domain;

namespace RakionServer.World.CharSelect;

public sealed record CharList
{
	public string DisplayName { get; init; } = "";


	public ClanLoginSnapshot Clan { get; init; } = ClanLoginSnapshot.Empty;


	public uint ServerTimeMarker { get; init; }

	public uint PowerTimeMarker { get; init; }

	public ushort Country { get; init; }

	public ushort NetworkSlot { get; init; }

	public byte SlotCount { get; init; } = 3;


	public uint Gold { get; init; }

	public uint Cash { get; init; }

	public uint PowerPackMarker { get; init; }

	public ushort PowerLevelPoint { get; init; }

	public uint StageLevelFreeMarker { get; init; }

	public uint UdpSessionKey { get; init; }

	public IReadOnlyList<CharSummary> Chars { get; init; } = Array.Empty<CharSummary>();

}
