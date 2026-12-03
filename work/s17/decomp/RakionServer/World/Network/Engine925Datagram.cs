using System;
using System.Buffers.Binary;
using RakionServer.Common;

namespace RakionServer.World.Network;

public static class Engine925Datagram
{
	public const int HeaderSize = 7;

	public const int BotPeerPort = 1183;

	public const uint UdpIv = 108489u;

	public const ushort CrcSeed = 62;

	public static readonly byte[] UdpKey = new byte[16]
	{
		128, 123, 12, 221, 195, 135, 210, 87, 29, 31,
		26, 208, 82, 144, 46, 153
	};

	private const int TrailerSize = 4;

	private static readonly PacketCrypto Crypto = NewCrypto();

	private static readonly ushort[] CrcTable = BuildCrcTable();

	public static byte[] FromTunnelBody(ReadOnlySpan<byte> body, uint sequence, byte seat)
	{
		if (body.Length < 2)
		{
			throw new ArgumentException("Cuerpo de túnel sin tipo.", "body");
		}
		byte[] array = new byte[7 + body.Length - 2];
		body.Slice(0, 2).CopyTo(array);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), sequence);
		array[6] = seat;
		body.Slice(2, body.Length - 2).CopyTo(array.AsSpan(7));
		return array;
	}

	public static byte[] Seal(ReadOnlySpan<byte> message)
	{
		if (message.Length < 7 || message.Length > 65535)
		{
			throw new ArgumentException("Mensaje CNet fuera de rango.", "message");
		}
		byte[] array = Crypto.Encrypt(message);
		byte[] array2 = new byte[array.Length + 4];
		Span<byte> destination = array2;
		array.CopyTo(destination);
		ref Span<byte> reference = ref destination;
		int num = array.Length;
		BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(num, reference.Length - num), (ushort)message.Length);
		reference = ref destination;
		num = array.Length + 2;
		BinaryPrimitives.WriteUInt16BigEndian(reference.Slice(num, reference.Length - num), Crc16(destination.Slice(0, array.Length + 2), 62));
		return array2;
	}

	public static ushort Crc16(ReadOnlySpan<byte> data, ushort crc = 62)
	{
		ReadOnlySpan<byte> readOnlySpan = data;
		for (int i = 0; i < readOnlySpan.Length; i++)
		{
			byte b = readOnlySpan[i];
			crc = (ushort)((crc << 8) ^ CrcTable[((crc >> 8) ^ b) & 0xFF]);
		}
		return crc;
	}

	private static PacketCrypto NewCrypto()
	{
		PacketCrypto packetCrypto = new PacketCrypto();
		packetCrypto.Enable(UdpKey, 108489u);
		return packetCrypto;
	}

	private static ushort[] BuildCrcTable()
	{
		ushort[] array = new ushort[256];
		for (int i = 0; i < array.Length; i++)
		{
			int num = i << 8;
			for (int j = 0; j < 8; j++)
			{
				num = ((((uint)num & 0x8000u) != 0) ? ((num << 1) ^ 0x8005) : (num << 1));
			}
			array[i] = (ushort)num;
		}
		return array;
	}
}
