using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct ChristmasKillReport(float X, float Y, float Z)
{
	public const float Limit = 100000f;

	public static bool TryParse(ReadOnlySpan<byte> payload, out ChristmasKillReport report)
	{
		report = default(ChristmasKillReport);
		if (payload.Length < 12)
		{
			return false;
		}
		float num = BinaryPrimitives.ReadSingleLittleEndian(payload);
		ref ReadOnlySpan<byte> reference = ref payload;
		float num2 = BinaryPrimitives.ReadSingleLittleEndian(reference.Slice(4, reference.Length - 4));
		reference = ref payload;
		float num3 = BinaryPrimitives.ReadSingleLittleEndian(reference.Slice(8, reference.Length - 8));
		if (!InRange(num) || !InRange(num2) || !InRange(num3))
		{
			return false;
		}
		report = new ChristmasKillReport(num, num2, num3);
		return true;
	}

	private static bool InRange(float value)
	{
		if (float.IsFinite(value))
		{
			return Math.Abs(value) <= 100000f;
		}
		return false;
	}
}
