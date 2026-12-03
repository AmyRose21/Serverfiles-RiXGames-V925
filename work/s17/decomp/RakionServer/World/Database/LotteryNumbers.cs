namespace RakionServer.World.Database;

public sealed record LotteryNumbers(byte No1, byte No2, byte No3, byte No4, byte No5)
{
	public byte[] ToArray()
	{
		return new byte[5] { No1, No2, No3, No4, No5 };
	}
}
