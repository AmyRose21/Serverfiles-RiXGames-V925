using System.Buffers.Binary;

namespace RakionServer.World.Network;

public static class ComposeFrames
{
	public const ushort ComposeOpcode = 285;

	public const ushort RemoveOpcode = 330;

	public const ushort ExtractOpcode = 337;

	public const byte Success = 0;

	public const byte DbError = 1;

	public const byte Inconsistent = 2;

	public const byte NotApplicable = 3;

	public static byte[] Result(ushort opcode, byte status)
	{
		byte[] array = new byte[4];
		BinaryPrimitives.WriteUInt16LittleEndian(array, opcode);
		array[2] = status;
		return array;
	}
}
