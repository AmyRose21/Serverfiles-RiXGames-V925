using System;
using System.Buffers.Binary;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Network;

public readonly record struct InventoryBuyRequest
{
	public ushort ItemId { get; init; }

	public byte Currency { get; init; }

	public byte CouponFlag { get; init; }

	public ushort CouponSlot { get; init; }

	public bool UsesCoupon => CouponFlag == 1;

	public bool PaysGold
	{
		get
		{
			if (Currency != 0)
			{
				return !LimitedSale;
			}
			return false;
		}
	}

	public bool LimitedSale { get; init; }

	public byte Quantity { get; init; }

	public bool SpecialDiscount { get; init; }

	public InventoryBuyRequest(ushort ItemId, byte Currency, byte CouponFlag, ushort CouponSlot)
	{
		LimitedSale = false;
		SpecialDiscount = false;
		this.ItemId = ItemId;
		this.Currency = Currency;
		this.CouponFlag = CouponFlag;
		this.CouponSlot = CouponSlot;
		Quantity = 1;
	}

	public static bool TryParse925(ReadOnlySpan<byte> payload, out InventoryBuyRequest request)
	{
		request = default(InventoryBuyRequest);
		if (payload.Length < 4)
		{
			return false;
		}
		byte b = (byte)((payload.Length > 5) ? payload[5] : 0);
		if (b == 1 && payload.Length < 7)
		{
			return false;
		}
		InventoryBuyRequest inventoryBuyRequest = new InventoryBuyRequest(BinaryPrimitives.ReadUInt16LittleEndian(payload), payload[2], b, (ushort)((b == 1) ? payload[6] : 0))
		{
			Quantity = (byte)((payload.Length <= 4) ? 1 : payload[4]),
			LimitedSale = (payload[3] == 1),
			SpecialDiscount = (payload.Length > 7 && payload[7] == 1)
		};
		request = inventoryBuyRequest;
		return true;
	}

	[CompilerGenerated]
	public void Deconstruct(out ushort ItemId, out byte Currency, out byte CouponFlag, out ushort CouponSlot)
	{
		ItemId = this.ItemId;
		Currency = this.Currency;
		CouponFlag = this.CouponFlag;
		CouponSlot = this.CouponSlot;
	}
}
