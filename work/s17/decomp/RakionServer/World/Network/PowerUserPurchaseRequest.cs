using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct PowerUserPurchaseRequest(byte Mode, byte CouponFlag, ushort CouponSlot)
{
	public bool UsesCoupon => CouponFlag == 1;

	public static bool TryParse(ReadOnlySpan<byte> payload, out PowerUserPurchaseRequest request)
	{
		request = default(PowerUserPurchaseRequest);
		if (payload.Length < 2 || payload[0] > 1)
		{
			return false;
		}
		byte b = payload[1];
		if (b != 0 && payload.Length < 4)
		{
			return false;
		}
		byte mode = payload[0];
		int couponSlot;
		if (b != 0)
		{
			couponSlot = BinaryPrimitives.ReadUInt16LittleEndian(payload.Slice(2, payload.Length - 2));
		}
		else
		{
			couponSlot = 0;
		}
		request = new PowerUserPurchaseRequest(mode, b, (ushort)couponSlot);
		return true;
	}
}
