using System;

namespace RakionServer.World.Database;

public sealed record PowerUserPurchaseResult(PowerUserPurchaseStatus Status, int Gold = 0, int Cash = 0, uint PowerTimeMarker = 0u, int PowerLevelPoints = 0, DateTime? ExpiresAt = null, int CouponRowId = 0, int CouponItemId = 0, int[]? Presents = null);
