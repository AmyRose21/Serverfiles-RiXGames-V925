namespace RakionServer.World.Database;

public sealed record EntitlementPurchaseResult(EntitlementPurchaseStatus Status, int Gold = 0, int Cash = 0, byte Value = 0, int CouponItemId = 0, int[]? Presents = null);
