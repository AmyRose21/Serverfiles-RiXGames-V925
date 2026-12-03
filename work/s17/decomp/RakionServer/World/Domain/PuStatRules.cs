namespace RakionServer.World.Domain;

public static class PuStatRules
{
	public static int? Points(int itemId)
	{
		return itemId switch
		{
			10079 => 3, 
			10080 => 6, 
			10081 => 1, 
			_ => null, 
		};
	}
}
