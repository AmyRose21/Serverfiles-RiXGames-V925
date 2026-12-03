using System;
using System.Buffers.Binary;
using System.Net;

namespace RakionServer.World.Network;

public static class NativeRelay925
{
	public readonly record struct Header(byte Tag, ushort SourceSlot, ushort TargetSlot);

	public const int HeaderSize = 8;

	public const ushort AllPeers = ushort.MaxValue;

	private const byte ChecksumSeed = 62;

	public const int MinimumDatagram = 15;

	public static byte[] ServerRelayModeFrame()
	{
		byte[] array = new byte[7];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 242);
		array[2] = 1;
		return array;
	}

	public static byte[] Key(IPAddress relayAddress, ushort relayPort)
	{
		byte[] array = new byte[8];
		BinaryPrimitives.WriteUInt16LittleEndian(array, relayPort);
		relayAddress.MapToIPv4().GetAddressBytes().CopyTo(array, 2);
		BinaryPrimitives.WriteUInt16BigEndian(array.AsSpan(6), relayPort);
		return array;
	}

	public static bool TryReadHeader(ReadOnlySpan<byte> datagram, Blowfish925 cipher, out Header header)
	{
		header = default(Header);
		if (datagram.Length < 15)
		{
			return false;
		}
		Span<byte> span = stackalloc byte[8];
		datagram.Slice(0, 8).CopyTo(span);
		cipher.TransformBlock(span, encrypt: false);
		if (span[6] != 0 || span[7] != 0 || span[0] != Checksum(span))
		{
			return false;
		}
		byte tag = span[1];
		ref Span<byte> reference = ref span;
		ushort sourceSlot = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(2, reference.Length - 2));
		reference = ref span;
		header = new Header(tag, sourceSlot, BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(4, reference.Length - 4)));
		if (header.SourceSlot != 0)
		{
			return header.TargetSlot != 0;
		}
		return false;
	}

	public static byte[] BuildHeader(Header header, Blowfish925 cipher)
	{
		byte[] array = new byte[8] { 0, header.Tag, 0, 0, 0, 0, 0, 0 };
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(2), header.SourceSlot);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(4), header.TargetSlot);
		array[0] = Checksum(array);
		cipher.TransformBlock(array, encrypt: true);
		return array;
	}

	private static byte Checksum(ReadOnlySpan<byte> plain)
	{
		byte b = 62;
		for (int i = 1; i < 8; i++)
		{
			b ^= plain[i];
		}
		return b;
	}
}
