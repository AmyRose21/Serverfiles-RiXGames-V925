using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public static class BotTelemetryDatagram
{
	public const ushort Type = 45178;

	public const ushort HeadlessType = 45179;

	public const int HeaderSize = 4;

	public static byte[] Wrap(ReadOnlySpan<byte> gameplay, bool headlessRelay = false)
	{
		if (gameplay.Length == 0 || gameplay.Length > 1196)
		{
			throw new ArgumentOutOfRangeException("gameplay");
		}
		byte[] array = new byte[4 + gameplay.Length];
		BinaryPrimitives.WriteUInt16LittleEndian(array, (ushort)(headlessRelay ? 45179 : 45178));
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(2), (ushort)gameplay.Length);
		gameplay.CopyTo(array.AsSpan(4));
		return array;
	}

	public static bool TryUnwrap(ReadOnlySpan<byte> packet, out ReadOnlySpan<byte> gameplay)
	{
		bool headlessRelay;
		return TryUnwrap(packet, out gameplay, out headlessRelay);
	}

	public static bool TryUnwrap(ReadOnlySpan<byte> packet, out ReadOnlySpan<byte> gameplay, out bool headlessRelay)
	{
		gameplay = default(ReadOnlySpan<byte>);
		headlessRelay = false;
		ushort num = (ushort)((packet.Length >= 2) ? BinaryPrimitives.ReadUInt16LittleEndian(packet) : 0);
		if (packet.Length <= 4 || (num != 45178 && num != 45179))
		{
			return false;
		}
		ref ReadOnlySpan<byte> reference = ref packet;
		if (BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(2, reference.Length - 2)) != packet.Length - 4)
		{
			return false;
		}
		reference = ref packet;
		gameplay = reference.Slice(4, reference.Length - 4);
		headlessRelay = num == 45179;
		return true;
	}
}
