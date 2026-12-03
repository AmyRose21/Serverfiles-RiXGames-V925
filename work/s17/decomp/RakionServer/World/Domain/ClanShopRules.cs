using RakionServer.World.Database;

namespace RakionServer.World.Domain;

public static class ClanShopRules
{
	public static class Status
	{
		public const byte Success = 0;

		public const byte Failed = 1;

		public const byte NotEnoughPoints = 2;

		public const byte InventoryFull = 3;
	}

	public static bool IsListed(int clanPointPrice)
	{
		return clanPointPrice > 0;
	}

	public static byte StatusOf(StorageMutationStatus status)
	{
		return status switch
		{
			StorageMutationStatus.Success => 0, 
			StorageMutationStatus.InsufficientFunds => 2, 
			StorageMutationStatus.NoSpace => 3, 
			_ => 1, 
		};
	}
}
