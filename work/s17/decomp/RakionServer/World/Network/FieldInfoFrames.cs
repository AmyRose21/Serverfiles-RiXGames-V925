using System;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class FieldInfoFrames
{
	public const ushort RecordOpcode = 65;

	public const int Record925Length = 266;

	public const int Roster925Length = 270;

	public const int NameOffset = 0;

	public const int NameSize = 41;

	public const int PasswordOffset = 41;

	public const int PasswordSize = 9;

	public const int DescriptionOffset = 50;

	public const int DescriptionSize = 201;

	public const int OptionsOffset = 251;

	public const int OptionsSize = 15;

	private static readonly byte[] DefaultOptions925 = new byte[15]
	{
		1, 1, 0, 1, 88, 2, 0, 1, 10, 0,
		3, 1, 0, 0, 1
	};

	public static bool EchoOnJoin925 => Environment.GetEnvironmentVariable("RAKION_V925_ECHO_0X41") == "1";

	public static byte[] Record925(Field field, int length = 266)
	{
		if (length < 251)
		{
			throw new ArgumentOutOfRangeException("length");
		}
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteFixed(Clamp(field.Name, 40), 41).WriteFixed(Clamp(field.Password, 8), 9).WriteFixed(Clamp(field.Description, 200), 201)
			.WriteBytes(Options925(field, length - 251).ToArray());
		return packetWriter.ToArray();
	}

	public static ReadOnlySpan<byte> Options925(Field field)
	{
		return Options925(field, 15);
	}

	public static ReadOnlySpan<byte> Options925(Field field, int size)
	{
		if (size <= 0)
		{
			return ReadOnlySpan<byte>.Empty;
		}
		byte[] array = OptionsOverride925(size);
		if (array != null)
		{
			return array;
		}
		byte[] createRecord = field.CreateRecord925;
		if (createRecord != null && createRecord.Length >= 251 + size)
		{
			return createRecord.AsSpan(251, size);
		}
		byte[] array2 = new byte[size];
		int num = ((createRecord != null) ? Math.Max(0, Math.Min(size, createRecord.Length - 251)) : 0);
		if (num > 0)
		{
			Array.Copy(createRecord, 251, array2, 0, num);
		}
		for (int i = num; i < size && i < DefaultOptions925.Length; i++)
		{
			array2[i] = DefaultOptions925[i];
		}
		return array2;
	}

	private static byte[]? OptionsOverride925(int size)
	{
		string environmentVariable = Environment.GetEnvironmentVariable("RAKION_V925_OPTIONS");
		if (string.IsNullOrWhiteSpace(environmentVariable))
		{
			return null;
		}
		environmentVariable = environmentVariable.Replace(" ", string.Empty).Replace("-", string.Empty).Replace("0x", string.Empty, StringComparison.OrdinalIgnoreCase);
		if (environmentVariable.Length % 2 != 0)
		{
			return null;
		}
		byte[] array;
		try
		{
			array = Convert.FromHexString(environmentVariable);
		}
		catch (FormatException)
		{
			return null;
		}
		byte[] array2 = new byte[size];
		Array.Copy(array, array2, Math.Min(size, array.Length));
		return array2;
	}

	public static byte Stage925(Field field)
	{
		return Options925(field)[0];
	}

	private static string Clamp(string value, int max)
	{
		return GameText.Clamp(value, max);
	}
}
