using System;

namespace RakionServer.World.Database;

public sealed record LimitedSaleClaim(DateTime SaleStart, int ItemId, int Quantity);
