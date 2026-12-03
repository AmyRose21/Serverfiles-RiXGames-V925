namespace RakionServer.World.Domain;

public readonly record struct EquippedRow(ushort[]? Sockets, ItemGrade? Grade);
