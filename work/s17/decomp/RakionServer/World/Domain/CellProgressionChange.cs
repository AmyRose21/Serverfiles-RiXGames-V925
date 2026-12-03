namespace RakionServer.World.Domain;

public readonly record struct CellProgressionChange(EquippedCellState Before, EquippedCellState After, uint ReportedExp, uint AppliedExp);
