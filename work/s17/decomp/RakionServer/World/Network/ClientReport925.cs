using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public static class ClientReport925
{
	public enum Kind
	{
		Invalid,
		Status,
		Payload
	}

	public const uint MaxPayload = 8192u;

	private const int Header = 5;

	private const int MaxPadding = 11;

	public static Kind Classify(byte[] data, out int status, out uint length)
	{
		status = 0;
		length = 0u;
		if (data.Length < 5)
		{
			return Kind.Invalid;
		}
		length = BinaryPrimitives.ReadUInt32LittleEndian(data.AsSpan(1));
		if (data[0] == 0 && (int)length < 0)
		{
			if (data.Length - 5 > 11 || !IsZero(data, 5))
			{
				return Kind.Invalid;
			}
			status = (int)length;
			length = 0u;
			return Kind.Status;
		}
		if (length > 8192 || length > data.Length - 5 || data.Length - 5 - length > 11)
		{
			return Kind.Invalid;
		}
		if (!IsZero(data, (int)(5 + length)))
		{
			return Kind.Invalid;
		}
		return Kind.Payload;
	}

	private static bool IsZero(byte[] data, int start)
	{
		for (int i = start; i < data.Length; i++)
		{
			if (data[i] != 0)
			{
				return false;
			}
		}
		return true;
	}
}
