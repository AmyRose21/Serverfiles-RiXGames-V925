namespace RakionServer.World.Domain;

public sealed record PendingEnchant(EnchantSelection Selection, byte Result, int NewLevel, double Chance, int ConfigVersion, uint[] Serials, string OperationId, long? MinExp = null);
