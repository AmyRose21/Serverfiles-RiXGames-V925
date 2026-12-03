namespace RakionServer.World.Database;

public sealed record StoragePurchaseResult(StorageMutationStatus Status, int Balance = 0, StorageGrant[]? Grants = null, int[]? RowIds = null, int[]? Presents = null, int CouponRowId = 0, int CouponItemId = 0, int CouponDiscount = 0, int LimitedSaleRemaining = -1);
