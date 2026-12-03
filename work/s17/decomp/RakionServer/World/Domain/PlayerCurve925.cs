using System;
using System.Buffers.Binary;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class PlayerCurve925
{
	public const int FileSize = 15749;

	public const int SeriesOffset = 1200;

	public const int Classes = 6;

	public const int Levels = 99;

	public const uint NoNextLevel = 9999999u;

	public static Dictionary<(byte Cls, byte Level), int> Parse(ReadOnlySpan<byte> data)
	{
		if (data.Length != 15749)
		{
			throw new FormatException($"players.dat v925 debe medir {15749} B; mide {data.Length} B.");
		}
		Dictionary<(byte, byte), int> dictionary = new Dictionary<(byte, byte), int>();
		for (int i = 0; i < 6; i++)
		{
			ReadOnlySpan<byte> readOnlySpan = data.Slice(1200 + i * 99 * 4, 396);
			uint num = 0u;
			for (int j = 0; j < 99; j++)
			{
				int num2 = j * 4;
				uint num3 = BinaryPrimitives.ReadUInt32LittleEndian(readOnlySpan.Slice(num2, readOnlySpan.Length - num2));
				if (j == 98 && num3 == 9999999)
				{
					break;
				}
				if (num3 <= num || num3 >= 9999999)
				{
					throw new FormatException($"Curva de la clase {i} no es creciente en el nivel {j + 1}.");
				}
				dictionary[((byte)i, (byte)(j + 1))] = (int)num3;
				num = num3;
			}
		}
		return dictionary;
	}
}
