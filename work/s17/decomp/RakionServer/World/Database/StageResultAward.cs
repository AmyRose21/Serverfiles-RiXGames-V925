namespace RakionServer.World.Database;

public readonly record struct StageResultAward(byte Rank, uint ReportedExp, uint ReportedGold, uint CellExpSlot1, uint CellExpSlot2, uint CellExpSlot3, uint AppliedExp, uint AppliedGold);
