namespace RakionServer.World.Domain;

public readonly record struct FieldPotionUseContext(byte Cell, int RequestedItemId, byte FieldMode, byte UnlockedSlots, int EquippedItemId, int Count, bool Used);
