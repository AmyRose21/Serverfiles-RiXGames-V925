using System;
using System.Buffers.Binary;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class LoginRewardFrames925
{
	public const byte ResultOk = 0;

	public const byte ResultNotEnough = 2;

	public static byte[] State(LoginGauge gauge)
	{
		byte[] array = new byte[9];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 239);
		checked
		{
			BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(2), (ushort)gauge.Minutes);
			BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(4), (ushort)LoginRewardRules.MinutesForNextBar(gauge.Ready));
			array[6] = (byte)gauge.Ready;
			array[7] = 10;
			array[8] = LoginRewardRules.Tier(gauge.Ready);
			return array;
		}
	}

	public static byte[] Result(byte result, LoginPrize prize = default(LoginPrize))
	{
		byte[] array = new byte[46];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 240);
		array[2] = result;
		if (result != 0)
		{
			return array;
		}
		array[3] = (byte)prize.Kind;
		checked
		{
			if (prize.Kind == LoginPrizeKind.Item)
			{
				BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(8), (ushort)prize.ItemId);
			}
			else
			{
				BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(4), (uint)prize.Amount);
			}
			return array;
		}
	}
}
