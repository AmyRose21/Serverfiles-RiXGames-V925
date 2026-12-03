namespace RakionServer.World.Database;

public sealed record CharacterPayment(byte Type, ushort Slot = 0, int StorageRowId = 0, int ItemId = 0)
{
	public bool UsesCoupon => Type == 1;
}
