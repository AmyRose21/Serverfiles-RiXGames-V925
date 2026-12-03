using System;
using System.Buffers.Binary;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public static class CreatureCurve925
{
	public const int CreatureCount = 160;

	public const int Levels = 99;

	public const int BlockSize = 8316;

	public const int ExpSeriesOffset = 396;

	public const int SecondarySize = 363;

	public const int FileSize = 1388640;

	public static Dictionary<(int Npc, byte Level), long> Parse(ReadOnlySpan<byte> data)
	{
		if (data.Length != 1388640)
		{
			throw new FormatException($"creatures.dat v925 debe medir {1388640} B; mide {data.Length} B.");
		}
		Dictionary<(int, byte), long> dictionary = new Dictionary<(int, byte), long>();
		for (int i = 0; i < 160; i++)
		{
			ReadOnlySpan<byte> source = data.Slice(i * 8316 + 396, 396);
			if (BinaryPrimitives.ReadUInt32LittleEndian(source) == uint.MaxValue)
			{
				continue;
			}
			dictionary[(i, 1)] = 0L;
			long num = 0L;
			for (int j = 0; j < 99; j++)
			{
				int num2 = j * 4;
				long num3 = BinaryPrimitives.ReadUInt32LittleEndian(source.Slice(num2, source.Length - num2));
				if (num3 < num)
				{
					throw new FormatException($"Curva de la criatura {i} no es creciente en el nivel {j + 1}.");
				}
				dictionary[(i, (byte)(j + 2))] = num3;
				num = num3;
			}
		}
		return dictionary;
	}
}
