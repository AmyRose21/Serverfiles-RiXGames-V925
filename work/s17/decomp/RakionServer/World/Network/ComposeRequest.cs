using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct ComposeRequest(byte ConsumableSlot, ushort ConsumableItemId, byte FormSlot, ushort FormItemId, byte BaseSlot, ushort BaseItemId)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out ComposeRequest request)
	{
		request = default(ComposeRequest);
		if (payload.Length < 9)
		{
			return false;
		}
		byte consumableSlot = payload[0];
		ref ReadOnlySpan<byte> reference = ref payload;
		ushort consumableItemId = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(1, reference.Length - 1));
		byte formSlot = payload[3];
		reference = ref payload;
		ushort formItemId = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(4, reference.Length - 4));
		byte baseSlot = payload[6];
		reference = ref payload;
		request = new ComposeRequest(consumableSlot, consumableItemId, formSlot, formItemId, baseSlot, BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(7, reference.Length - 7)));
		return true;
	}
}
