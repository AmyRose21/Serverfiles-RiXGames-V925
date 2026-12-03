using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct GradeUpRequest(byte TargetCell, ushort TargetId, byte ToolCell, ushort ToolId)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out GradeUpRequest request)
	{
		request = default(GradeUpRequest);
		if (payload.Length < 6)
		{
			return false;
		}
		byte targetCell = payload[0];
		ref ReadOnlySpan<byte> reference = ref payload;
		ushort targetId = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(1, reference.Length - 1));
		byte toolCell = payload[3];
		reference = ref payload;
		request = new GradeUpRequest(targetCell, targetId, toolCell, BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(4, reference.Length - 4)));
		return true;
	}
}
