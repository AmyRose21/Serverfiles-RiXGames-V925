namespace RakionServer.World.Domain;

public readonly record struct AttendanceState(string Cycle, int Stamps, int LastDay);
