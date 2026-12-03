using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public sealed record PresentAcceptResult(PresentAcceptStatus Status, int StorageRowId = 0, int ItemId = 0, ushort Slot = 0, byte Level = 0, int ResponseValue = 0)
{
	public int LimitTime { get; init; }

	public int PeriodStart { get; init; }

	public bool Posted { get; init; }

	public int Appearance { get; init; }

	public ushort[]? Sockets { get; init; }

	public ItemGrade? Grade { get; init; }

	public int Count { get; init; } = 1;

}
