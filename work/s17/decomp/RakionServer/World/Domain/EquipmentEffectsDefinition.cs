using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record EquipmentEffectsDefinition(int ItemId, IReadOnlyList<EquipmentEffectDefinition> Effects);
