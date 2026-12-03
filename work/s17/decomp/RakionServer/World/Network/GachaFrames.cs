using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public static class GachaFrames
{
	public const byte Success = 0;

	public const byte Failed = 1;

	public const byte DrawNoMoney = 3;

	public const byte PreviewNoMoney = 2;

	public const byte TicketFirst = 1;

	public const byte TicketSecond = 2;

	public static byte[] DrawResult(byte status, ushort prize = 0, ReadOnlySpan<int> fillers = default(ReadOnlySpan<int>))
	{
		byte[] array = new byte[11];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 334);
		array[2] = status;
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(3), prize);
		WriteFillers(array.AsSpan(5), fillers);
		return array;
	}

	public static byte[] PreviewResult(byte status, ReadOnlySpan<int> fillers = default(ReadOnlySpan<int>))
	{
		byte[] array = new byte[9];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 335);
		array[2] = status;
		WriteFillers(array.AsSpan(3), fillers);
		return array;
	}

	public static byte[] Tickets(bool notify, int first, int second, byte type = 0, int addedFirst = 0, int addedSecond = 0)
	{
		byte[] array = new byte[12];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 340);
		array[2] = (notify ? ((byte)1) : ((byte)0));
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(3), Clamp(first));
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(5), Clamp(second));
		array[7] = type;
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(8), Clamp(addedFirst));
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(10), Clamp(addedSecond));
		return array;
	}

	private static void WriteFillers(Span<byte> target, ReadOnlySpan<int> fillers)
	{
		for (int i = 0; i < fillers.Length && i < 3; i++)
		{
			int num = i * 2;
			BinaryPrimitives.WriteUInt16LittleEndian(target.Slice(num, target.Length - num), checked((ushort)fillers[i]));
		}
	}

	private static ushort Clamp(int value)
	{
		return (ushort)Math.Clamp(value, 0, 65535);
	}
}
