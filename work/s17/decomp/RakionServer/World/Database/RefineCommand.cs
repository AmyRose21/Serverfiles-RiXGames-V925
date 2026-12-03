using System;
using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public sealed record RefineCommand(int UserId, StorageItem? Consumed, Func<RefineState, int, RefineState?> Change, DevelopRecipe? Post = null);
