namespace RakionServer.World.Database;

public sealed record FieldPotionConsumeRequest(int UserId, int CharacterId, byte Cell, int ItemId);
