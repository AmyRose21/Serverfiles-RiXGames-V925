using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record ScheduleWindow(string Name, string Target, DateTime? From, DateTime? To, IReadOnlySet<DayOfWeek> Days, TimeSpan? DayStart, TimeSpan? DayEnd, string? File);
