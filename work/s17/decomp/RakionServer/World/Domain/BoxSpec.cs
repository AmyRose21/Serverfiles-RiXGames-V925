using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record BoxSpec(byte MinLevel, IReadOnlyList<BoxPrize> Fixed, IReadOnlyList<BoxPrize> OneOf);
