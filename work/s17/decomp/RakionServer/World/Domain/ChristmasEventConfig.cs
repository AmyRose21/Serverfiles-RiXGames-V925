using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record ChristmasEventConfig(bool Active, int CreatureId, IReadOnlyList<byte> Markers, int SpawnChance, IReadOnlySet<byte> Modes, IReadOnlyList<ChristmasGift> Gifts);
