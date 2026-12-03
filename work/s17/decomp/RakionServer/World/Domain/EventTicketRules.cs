namespace RakionServer.World.Domain;

public static class EventTicketRules
{
	public static int? Amount(int itemId)
	{
		return itemId switch
		{
			10208 => 1, 
			10209 => 5, 
			10210 => 10, 
			10211 => 20, 
			10212 => 50, 
			_ => null, 
		};
	}
}
