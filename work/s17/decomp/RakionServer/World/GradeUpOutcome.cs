using RakionServer.World.Domain;

namespace RakionServer.World;

public readonly record struct GradeUpOutcome(byte Result, ItemGrade Grade, byte[] AddedOptions, bool Consumed);
