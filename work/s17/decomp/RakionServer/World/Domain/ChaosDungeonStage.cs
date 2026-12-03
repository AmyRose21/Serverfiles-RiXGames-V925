using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record ChaosDungeonStage(byte StageId, string Name, IReadOnlyList<ChaosDungeonRank> Ranks, IReadOnlyList<ChristmasGift> Items, int ItemCount);
