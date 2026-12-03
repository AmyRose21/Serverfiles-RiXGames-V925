using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record PremiumPackDefinition(int Id, int ItemId, int Days, bool Daily, IReadOnlyList<PremiumGift> Gifts);
