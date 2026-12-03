using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record CreatureComboGift(string Id, IReadOnlyList<int> Items, string Notice);
