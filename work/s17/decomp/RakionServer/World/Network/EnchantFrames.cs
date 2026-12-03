using System;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class EnchantFrames
{
	public const byte MaxLevel925 = 6;

	public const byte Inconsistent925 = 7;

	public const byte Failed925 = 9;

	public static byte[] Preview(PendingEnchant pending, uint fieldHandle, uint secondaryHandle)
	{
		EnchantSelection selection = pending.Selection;
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(0).WriteWord(40).WriteUInt32(fieldHandle);
		WriteDescriptor(packetWriter, selection.Target.Slot, pending.Serials[0]);
		WriteDescriptor(packetWriter, selection.Catalyst.Slot, pending.Serials[1]);
		packetWriter.WriteByte((byte)selection.Materials.Count);
		for (int i = 0; i < 3; i++)
		{
			if (i < selection.Materials.Count)
			{
				WriteDescriptor(packetWriter, selection.Materials[i].Slot, pending.Serials[i + 2]);
			}
			else
			{
				WriteDescriptor(packetWriter, 0, 0u);
			}
		}
		packetWriter.WriteByte(0).WriteUInt32(secondaryHandle).WriteByte(0);
		return packetWriter.ToArray();
	}

	public static byte[] Status(byte status)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(116).WriteByte(status);
		return packetWriter.ToArray();
	}

	public static byte[] Result(byte result, byte target, byte catalyst, ReadOnlySpan<byte> materials)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(116).WriteByte(result).WriteByte(target)
			.WriteByte(catalyst)
			.WriteByte((byte)materials.Length);
		ReadOnlySpan<byte> readOnlySpan = materials;
		for (int i = 0; i < readOnlySpan.Length; i++)
		{
			byte value = readOnlySpan[i];
			packetWriter.WriteByte(value);
		}
		return packetWriter.ToArray();
	}

	public static byte Status925(byte status)
	{
		switch (status)
		{
		case 6:
		case 8:
			return 6;
		case 7:
			return 7;
		default:
			return 9;
		}
	}

	public static bool TryParse925(ReadOnlySpan<byte> payload, out byte target, out byte catalyst, out byte[] materials)
	{
		target = (catalyst = 0);
		materials = Array.Empty<byte>();
		if (payload.Length < 3 || payload[2] > 3 || payload.Length < 3 + payload[2])
		{
			return false;
		}
		target = payload[0];
		catalyst = payload[1];
		materials = payload.Slice(3, payload[2]).ToArray();
		return true;
	}

	public static byte[] Result925(byte result, byte target, byte catalyst, ReadOnlySpan<byte> materials, Shop925Writer.StorageRecord record)
	{
		if (((uint)(result - 6) <= 1u || result == 9) ? true : false)
		{
			return Status(result);
		}
		byte[] array = new byte[56];
		Shop925Writer.WriteStorageRecord(array, record);
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(116).WriteByte(result).WriteByte(target)
			.WriteByte(catalyst)
			.WriteByte((byte)materials.Length);
		ReadOnlySpan<byte> readOnlySpan = materials;
		for (int i = 0; i < readOnlySpan.Length; i++)
		{
			byte value = readOnlySpan[i];
			packetWriter.WriteByte(value);
		}
		packetWriter.WriteBytes(array);
		return packetWriter.ToArray();
	}

	public static byte[][] ConsumedCellsCleared925(byte catalyst, ReadOnlySpan<byte> materials)
	{
		byte[][] array = new byte[1 + materials.Length][];
		array[0] = Shop925Writer.StorageCellCleared(catalyst);
		for (int i = 0; i < materials.Length; i++)
		{
			array[i + 1] = Shop925Writer.StorageCellCleared(materials[i]);
		}
		return array;
	}

	private static void WriteDescriptor(PacketWriter writer, byte slot, uint serial)
	{
		writer.WriteByte(slot).WriteUInt32(serial);
	}
}
