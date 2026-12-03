using System.Collections.Generic;

namespace RakionServer.World;

public sealed record StageResultReport(byte StageId, byte Rank, IReadOnlyList<ushort> MapSlots, uint ReportedExp, uint ReportedGold, uint CellExpSlot1, uint CellExpSlot2, uint CellExpSlot3);
