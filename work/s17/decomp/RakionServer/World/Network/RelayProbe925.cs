using System;
using System.Buffers.Binary;
using System.Net;

namespace RakionServer.World.Network;

public static class RelayProbe925
{
	public static bool TryReply(ReadOnlySpan<byte> packet, IPEndPoint peer, bool allowRemote, out byte[] reply)
	{
		reply = Array.Empty<byte>();
		if (packet.Length != 20 || (!allowRemote && !IPAddress.IsLoopback(peer.Address)))
		{
			return false;
		}
		int num = 12345;
		ref ReadOnlySpan<byte> reference;
		for (int i = 0; i < 18; i += 2)
		{
			int num2 = num;
			reference = ref packet;
			int num3 = i;
			num = num2 + BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(num3, reference.Length - num3));
		}
		ushort num4 = (ushort)num;
		reference = ref packet;
		if (num4 != BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(18, reference.Length - 18)))
		{
			return false;
		}
		byte[] array = new byte[16];
		ushort num5 = BinaryPrimitives.ReadUInt16LittleEndian(packet);
		for (int j = 0; j < 16; j += 2)
		{
			reference = ref packet;
			int num3 = j + 2;
			ushort num6 = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(num3, reference.Length - num3));
			BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(j), (ushort)(num6 - num5));
			num5 = num6;
		}
		if (BinaryPrimitives.ReadUInt16LittleEndian(array) != 6402 || BinaryPrimitives.ReadUInt32LittleEndian(array.AsSpan(2)) != 12345)
		{
			return false;
		}
		peer.Address.MapToIPv4().GetAddressBytes().CopyTo(array, 6);
		BinaryPrimitives.WriteUInt16BigEndian(array.AsSpan(10), (ushort)peer.Port);
		reply = new byte[20];
		num5 = BinaryPrimitives.ReadUInt16LittleEndian(packet);
		BinaryPrimitives.WriteUInt16LittleEndian(reply, num5);
		num = 12345 + num5;
		for (int k = 0; k < 16; k += 2)
		{
			num5 += BinaryPrimitives.ReadUInt16LittleEndian(array.AsSpan(k));
			BinaryPrimitives.WriteUInt16LittleEndian(reply.AsSpan(k + 2), num5);
			num += num5;
		}
		BinaryPrimitives.WriteUInt16LittleEndian(reply.AsSpan(18), (ushort)num);
		return true;
	}
}
