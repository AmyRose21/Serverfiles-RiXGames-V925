using System;
using System.Buffers.Binary;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

internal static class KillRankingFrames925
{
	public const ushort Opcode = 754;

	public const uint Magic = 892483915u;

	public const byte Version = 1;

	public const int BodyLength = 40;

	public static byte[] Build(int characterId, KillRanking ranking)
	{
		byte[] array = new byte[42];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 754);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), 892483915u);
		array[6] = 1;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(10), checked((uint)characterId));
		ranking.Write(array.AsSpan(14));
		return array;
	}
}
