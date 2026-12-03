namespace RakionServer.World.Domain;

public static class ExpBagRules
{
	public static uint? Amount(int itemId)
	{
		return itemId switch
		{
			10085 => 10000u, 
			10086 => 100000u, 
			10101 => 10000u, 
			10253 => 600000u, 
			10254 => 200000u, 
			10258 => 200000u, 
			_ => null, 
		};
	}
}
