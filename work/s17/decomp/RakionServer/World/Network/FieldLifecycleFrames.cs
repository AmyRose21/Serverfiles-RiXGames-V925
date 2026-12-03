using System.Buffers.Binary;

namespace RakionServer.World.Network;

public static class FieldLifecycleFrames
{
	public static byte[] Spawn(byte seat)
	{
		return new byte[2] { 0, seat };
	}

	public static byte[] SpawnRejected(byte seat, byte status)
	{
		return new byte[2] { status, seat };
	}

	public static byte[] Exit(byte seat)
	{
		return new byte[1] { seat };
	}

	public static byte[] ExitExperience(int remainingExperience)
	{
		byte[] array = new byte[4];
		BinaryPrimitives.WriteInt32LittleEndian(array, remainingExperience);
		return array;
	}

	public static byte[] Death(byte victimSeat, byte cause, byte killerSeat, byte scoreA, byte scoreB)
	{
		return new byte[5] { victimSeat, cause, killerSeat, scoreA, scoreB };
	}
}
