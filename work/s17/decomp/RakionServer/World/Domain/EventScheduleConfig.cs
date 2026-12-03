using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record EventScheduleConfig(bool Enabled, IReadOnlyList<ScheduleWindow> Windows);
