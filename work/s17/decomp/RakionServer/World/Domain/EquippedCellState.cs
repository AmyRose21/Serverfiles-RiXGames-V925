namespace RakionServer.World.Domain;

public readonly record struct EquippedCellState(byte Slot, int RowId, int ItemId, uint ItemHandle, byte Level, long Exp);
