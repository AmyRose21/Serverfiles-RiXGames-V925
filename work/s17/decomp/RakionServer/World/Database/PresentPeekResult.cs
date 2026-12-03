namespace RakionServer.World.Database;

public sealed record PresentPeekResult(PresentPeekStatus Status, int PendingId = 0, int ItemId = 0, ushort ItemOption = 0, byte ItemLevel = 0, byte RowIndex = 0, ushort Sequence = 0)
{
	public string Sender { get; init; } = "";


	public string Note { get; init; } = "";


	public uint LimitTime { get; init; }
}
