namespace RakionServer.World.Database;

public sealed record PotionSlotPurchaseResult(EntitlementPurchaseStatus Status, int Gold = 0, int Cash = 0, byte PotionSlots = 0, int[]? Presents = null);
