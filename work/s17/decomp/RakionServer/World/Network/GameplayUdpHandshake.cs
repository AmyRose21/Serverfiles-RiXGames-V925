using System;
using System.Buffers.Binary;
using System.Net;

namespace RakionServer.World.Network;

public readonly record struct GameplayUdpHandshake
{
	public ushort Type { get; init; }

	public ushort Slot { get; init; }

	public uint SessionKey { get; init; }

	public IPEndPoint AdvertisedEndpoint { get; init; }

	public uint EchoData { get; init; }

	public const int PacketSize = 23;

	public const ushort Port1Type = 513;

	public const ushort Port2Type = 514;

	public static bool TryParse(ReadOnlySpan<byte> packet, ushort expectedType, out GameplayUdpHandshake value)
	{
		value = default(GameplayUdpHandshake);
		if (packet.Length < 23)
		{
			return false;
		}
		ushort num = BinaryPrimitives.ReadUInt16LittleEndian(packet);
		if (num != expectedType)
		{
			return false;
		}
		if (!NetworkEndpointCodec.TryRead(packet.Slice(13, 6), out IPEndPoint endpoint))
		{
			return false;
		}
		GameplayUdpHandshake gameplayUdpHandshake = new GameplayUdpHandshake
		{
			Type = num
		};
		ref ReadOnlySpan<byte> reference = ref packet;
		gameplayUdpHandshake.Slot = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(7, reference.Length - 7));
		reference = ref packet;
		gameplayUdpHandshake.SessionKey = BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(9, reference.Length - 9));
		gameplayUdpHandshake.AdvertisedEndpoint = endpoint;
		reference = ref packet;
		gameplayUdpHandshake.EchoData = BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(19, reference.Length - 19));
		value = gameplayUdpHandshake;
		return true;
	}

	public byte[] BuildEcho(byte endpointIndex)
	{
		byte[] array = new byte[12];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 513);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), EchoData);
		array[6] = endpointIndex;
		array[7] = endpointIndex;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(8), EchoData);
		return array;
	}
}
