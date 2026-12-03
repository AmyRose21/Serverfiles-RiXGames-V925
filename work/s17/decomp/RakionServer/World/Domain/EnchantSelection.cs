using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record EnchantSelection(int UserId, EnchantItemRef Target, int TargetLevel, EnchantItemRef Catalyst, IReadOnlyList<EnchantItemRef> Materials, byte TargetGrade = 1);
