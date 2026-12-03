using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record CreatureComboConfig(IReadOnlyList<int> Creatures, IReadOnlyList<StageJewelryBonus.Percent> Tiers, CreatureComboGift? Gift, string? CompleteNotice = null);
