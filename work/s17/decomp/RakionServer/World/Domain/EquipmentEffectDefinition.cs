namespace RakionServer.World.Domain;

public sealed record EquipmentEffectDefinition(int EffectType, int Terms, int Target, int TimeMs, int Chance, int Value, int DelayTimeMs);
