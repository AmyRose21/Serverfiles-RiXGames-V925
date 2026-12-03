using System;
using System.Buffers.Binary;
using RakionServer.Common;

namespace RakionServer.World.Network;

public readonly record struct MegaphoneRequest(byte Slot, ushort ItemId, string Text)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out MegaphoneRequest request)
	{
		request = default(MegaphoneRequest);
		if (payload.Length < 4)
		{
			return false;
		}
		int num = payload[3];
		if (num == 0 || num > 80 || payload.Length < 4 + num)
		{
			return false;
		}
		ReadOnlySpan<byte> readOnlySpan = payload.Slice(4, num);
		if (readOnlySpan.IndexOf<byte>(0) >= 0)
		{
			return false;
		}
		request = new MegaphoneRequest(payload[0], BinaryPrimitives.ReadUInt16LittleEndian(payload.Slice(1, payload.Length - 1)), GameText.GetString(readOnlySpan));
		return true;
	}
}
