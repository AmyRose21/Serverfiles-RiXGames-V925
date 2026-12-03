using System;
using System.Buffers.Binary;

namespace RakionServer.World.Domain;

public readonly record struct KillRanking(uint TotalKills, uint TotalRank, uint PrevTotalRank, uint TodayKills, uint DailyMax, uint DailyRank, uint PrevDailyRank)
{
	public const int WireLength = 28;

	public void Write(Span<byte> destination)
	{
		uint[] array = new uint[7] { TotalKills, TotalRank, PrevTotalRank, TodayKills, DailyMax, DailyRank, PrevDailyRank };
		for (int i = 0; i < array.Length; i++)
		{
			int num = i * 4;
			BinaryPrimitives.WriteUInt32LittleEndian(destination.Slice(num, destination.Length - num), array[i]);
		}
	}
}
