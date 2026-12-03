namespace RakionServer.World.Domain;

public sealed record DevelopRecipe(int ItemId, int Level, int LimitHours, int[] Cost);
