using System;
using System.Buffers.Binary;
using RakionServer.World.Database;

namespace RakionServer.World.Network;

public static class LotteryFrames
{
	public static byte[] PurchasePrecheck(LotteryPurchaseStatus status, uint gold, uint cash)
	{
		byte[] array = new byte[11];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 117);
		array[2] = (byte)status;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(3), gold);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(7), cash);
		return array;
	}

	public static byte[] PurchaseResult(LotteryPurchaseResult result)
	{
		byte[] array = new byte[15];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 117);
		array[2] = (byte)result.Status;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(3), (uint)result.Round);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(7), (uint)result.Gold);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(11), (uint)result.Cash);
		return array;
	}

	public static byte[] TicketPage(LotteryPageResult result)
	{
		if (result.Status != 0)
		{
			return new byte[3]
			{
				118,
				0,
				(byte)result.Status
			};
		}
		byte[] array = new byte[7 + result.Tickets.Count * 9];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 118);
		array[2] = 0;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(3), (uint)result.Tickets.Count);
		int num = 7;
		foreach (LotteryTicket ticket in result.Tickets)
		{
			BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(num), (uint)ticket.Round);
			ticket.Numbers.ToArray().CopyTo(array, num + 4);
			num += 9;
		}
		return array;
	}
}
