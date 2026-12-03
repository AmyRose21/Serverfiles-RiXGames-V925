using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public static class CellLevelFrames925
{
	public const ushort Opcode = 82;

	public const int SeatCount = 20;

	public static byte[] Levels(byte seat, byte characterLevel, ReadOnlySpan<byte> cellLevels)
	{
		if (seat >= 20 || cellLevels.Length != 3)
		{
			throw new ArgumentException("Asiento o celdas fuera del formato del 0x52.");
		}
		byte[] array = new byte[7];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 82);
		array[2] = seat;
		array[3] = characterLevel;
		cellLevels.CopyTo(array.AsSpan(4));
		return array;
	}
}
