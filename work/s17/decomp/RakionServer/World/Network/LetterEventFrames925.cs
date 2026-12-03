using System;
using System.Buffers.Binary;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class LetterEventFrames925
{
	public const byte LetterBox = 3;

	public const ushort DropOpcode = 124;

	public static byte[] DropPayload(LetterDrop drop, byte victimSeat)
	{
		byte[] obj = new byte[7] { 3, 0, 0, 0, 0, 0, 0 };
		BinaryPrimitives.WriteUInt32LittleEndian(obj.AsSpan(1), drop.Id);
		obj[5] = victimSeat;
		obj[6] = drop.Letter;
		return obj;
	}

	public static byte[] Letter(byte letter)
	{
		return new byte[4] { 123, 0, 3, letter };
	}

	public static byte[] State(LetterState state)
	{
		byte[] array = new byte[19];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 128);
		array[2] = 3;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(5), state.Points);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(9), state.Letters);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(13), state.Word0);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(15), state.Word1);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(17), state.Word2);
		return array;
	}
}
