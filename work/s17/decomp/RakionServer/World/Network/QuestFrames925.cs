using System;
using System.Buffers.Binary;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class QuestFrames925
{
	public const int NoQuest = -1;

	public const byte AbandonSuccess = 0;

	public const byte AbandonFailed = 1;

	public static byte[] Sync(ActiveQuest? quest)
	{
		return Record(220, quest);
	}

	public static byte[] Registered(ActiveQuest quest)
	{
		return Record(221, quest);
	}

	public static byte[] Progress(ActiveQuest quest)
	{
		byte[] array = new byte[10];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 350);
		BinaryPrimitives.WriteInt32LittleEndian(array.AsSpan(2), quest.QuestId);
		BinaryPrimitives.WriteInt32LittleEndian(array.AsSpan(6), quest.Progress);
		return array;
	}

	public static byte[] Abandoned(byte status)
	{
		return Short(222, status);
	}

	public static byte[] RewardDelivered()
	{
		return Short(224, 0);
	}

	private static byte[] Record(ushort opcode, ActiveQuest? quest)
	{
		byte[] array = new byte[18];
		BinaryPrimitives.WriteUInt16LittleEndian(array, opcode);
		BinaryPrimitives.WriteInt32LittleEndian(array.AsSpan(2), quest?.QuestId ?? (-1));
		if (quest.HasValue)
		{
			ActiveQuest valueOrDefault = quest.GetValueOrDefault();
			BinaryPrimitives.WriteInt32LittleEndian(array.AsSpan(6), valueOrDefault.Progress);
			BinaryPrimitives.WriteInt32LittleEndian(array.AsSpan(10), valueOrDefault.Goal);
			BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(14), checked((uint)valueOrDefault.ExpiryMarker));
			return array;
		}
		return array;
	}

	private static byte[] Short(ushort opcode, byte status)
	{
		byte[] array = new byte[7];
		BinaryPrimitives.WriteUInt16LittleEndian(array, opcode);
		array[2] = status;
		return array;
	}
}
