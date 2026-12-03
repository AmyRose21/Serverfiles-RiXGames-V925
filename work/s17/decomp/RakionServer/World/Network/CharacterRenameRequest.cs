using System;
using System.Buffers.Binary;
using System.Text;

namespace RakionServer.World.Network;

public readonly record struct CharacterRenameRequest(string Name, byte PaymentType, ushort PaymentValue)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out CharacterRenameRequest request)
	{
		request = default(CharacterRenameRequest);
		int num = payload.IndexOf<byte>(0);
		bool flag = ((num < 0 || num > 11) ? true : false);
		if (flag || payload.Length < num + 2)
		{
			return false;
		}
		byte b = payload[num + 1];
		ushort paymentValue = 0;
		if (b != 0)
		{
			int num2 = num + 2;
			if (payload.Length < num2 + 2)
			{
				return false;
			}
			int num3 = num2;
			paymentValue = BinaryPrimitives.ReadUInt16LittleEndian(payload.Slice(num3, payload.Length - num3));
		}
		request = new CharacterRenameRequest(Encoding.ASCII.GetString(payload.Slice(0, num)), b, paymentValue);
		return true;
	}
}
