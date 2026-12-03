using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record RoundCreatureEventConfig(bool Active, string Name, IReadOnlyList<RoundCreatureOption> Creatures, IReadOnlyList<byte> Markers, int SpawnChance, IReadOnlySet<byte> Modes, IReadOnlyList<ChristmasGift> Gifts);
