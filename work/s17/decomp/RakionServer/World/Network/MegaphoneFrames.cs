using System;
using System.Buffers.Binary;
using System.Text;
using RakionServer.Common;

namespace RakionServer.World.Network;

public static class MegaphoneFrames
{
	public enum Status : byte
	{
		Sent,
		SyncFailed,
		DbError,
		CoolingDown
	}

	public const int NameLength = 13;

	public const int TextLength = 81;

	public static byte[] Result(Status status, byte slot, ushort itemId)
	{
		byte[] obj = new byte[6]
		{
			233,
			0,
			(byte)status,
			slot,
			0,
			0
		};
		BinaryPrimitives.WriteUInt16LittleEndian(obj.AsSpan(4), itemId);
		return obj;
	}

	public static byte[] Broadcast(string senderName, string text)
	{
		byte[] array = new byte[97];
		array[0] = 234;
		byte[] bytes = Encoding.ASCII.GetBytes(senderName ?? "");
		bytes.AsSpan(0, Math.Min(bytes.Length, 12)).CopyTo(array.AsSpan(2));
		int num = GameText.Write(text, array.AsSpan(16, 80));
		array[15] = (byte)num;
		return array;
	}
}
