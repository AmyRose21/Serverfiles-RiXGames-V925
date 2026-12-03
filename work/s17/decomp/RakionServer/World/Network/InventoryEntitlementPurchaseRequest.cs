using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct InventoryEntitlementPurchaseRequest(byte CouponFlag, ushort CouponSlot)
{
	public bool UsesCoupon => CouponFlag == 1;

	public static bool TryParse(ReadOnlySpan<byte> payload, out InventoryEntitlementPurchaseRequest request)
	{
		request = default(InventoryEntitlementPurchaseRequest);
		if (payload.Length < 1)
		{
			return false;
		}
		byte b = payload[0];
		if (b != 0 && payload.Length < 3)
		{
			return false;
		}
		int couponSlot;
		if (b != 0)
		{
			couponSlot = BinaryPrimitives.ReadUInt16LittleEndian(payload.Slice(1, payload.Length - 1));
		}
		else
		{
			couponSlot = 0;
		}
		request = new InventoryEntitlementPurchaseRequest(b, (ushort)couponSlot);
		return true;
	}
}
