namespace RakionServer.World.Database;

public enum PresentAcceptStatus : byte
{
	Success,
	NotFirst,
	Empty,
	SlotOccupied,
	Failed
}
