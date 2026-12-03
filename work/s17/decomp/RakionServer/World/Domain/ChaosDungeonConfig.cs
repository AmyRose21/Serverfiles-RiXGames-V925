using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record ChaosDungeonConfig(bool Active, bool Notify, IReadOnlyList<ChaosDungeonStage> Stages);
