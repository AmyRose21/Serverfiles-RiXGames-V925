using System;
using System.Buffers.Binary;
using System.Text;
using RakionServer.Common;

namespace RakionServer.World.Network;

public readonly record struct PostStampRequest(int CharacterId, byte StampSlot, ushort StampId, string Recipient, byte ItemSlot, ushort ItemId, string Note)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out PostStampRequest request)
	{
		request = default(PostStampRequest);
		if (payload.Length < 8)
		{
			return false;
		}
		ref ReadOnlySpan<byte> reference = ref payload;
		int num = reference.Slice(7, reference.Length - 7).IndexOf<byte>(0);
		if ((num <= 0 || num > 16) ? true : false)
		{
			return false;
		}
		int num2 = 7 + num + 1;
		if (payload.Length < num2 + 12)
		{
			return false;
		}
		reference = ref payload;
		int num3 = num2 + 12;
		ReadOnlySpan<byte> span = reference.Slice(num3, reference.Length - num3);
		int num4 = span.IndexOf<byte>(0);
		if (num4 < 0)
		{
			num4 = span.Length;
		}
		num4 = Math.Min(num4, 100);
		int characterId = BinaryPrimitives.ReadInt32LittleEndian(payload);
		byte stampSlot = payload[4];
		reference = ref payload;
		ushort stampId = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(5, reference.Length - 5));
		string @string = Encoding.ASCII.GetString(payload.Slice(7, num));
		byte itemSlot = payload[num2];
		reference = ref payload;
		num3 = num2 + 1;
		request = new PostStampRequest(characterId, stampSlot, stampId, @string, itemSlot, BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(num3, reference.Length - num3)), GameText.GetString(span.Slice(0, num4)));
		return true;
	}
}
