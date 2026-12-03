using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct ParsHammerRequest(byte TargetSlot, ushort TargetItemId, byte HammerSlot, ushort HammerItemId)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out ParsHammerRequest request)
	{
		request = default(ParsHammerRequest);
		if (payload.Length < 6)
		{
			return false;
		}
		byte targetSlot = payload[0];
		ref ReadOnlySpan<byte> reference = ref payload;
		ushort targetItemId = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(1, reference.Length - 1));
		byte hammerSlot = payload[3];
		reference = ref payload;
		request = new ParsHammerRequest(targetSlot, targetItemId, hammerSlot, BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(4, reference.Length - 4)));
		return true;
	}
}
