using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct Dye925Request(byte GarmentCell, ushort GarmentId, byte DyeCell, ushort DyeId, uint Color)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out Dye925Request request)
	{
		request = default(Dye925Request);
		if (payload.Length < 10)
		{
			return false;
		}
		byte garmentCell = payload[0];
		ref ReadOnlySpan<byte> reference = ref payload;
		ushort garmentId = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(1, reference.Length - 1));
		byte dyeCell = payload[3];
		reference = ref payload;
		ushort dyeId = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(4, reference.Length - 4));
		reference = ref payload;
		request = new Dye925Request(garmentCell, garmentId, dyeCell, dyeId, BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(6, reference.Length - 6)));
		return true;
	}
}
