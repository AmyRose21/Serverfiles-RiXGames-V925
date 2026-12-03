using System;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class RefineFrames
{
	public const byte Ok = 0;

	public const byte Error = 1;

	public const byte Undissolvable = 3;

	public const byte NoRolls = 3;

	public const byte NotEnchantable = 4;

	public const byte MaterialsGiven = 1;

	public const byte MaterialsQuiet = 4;

	public static byte[] Dissolve(byte result, byte cell, int points, int rolls)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(208).WriteByte(result).WriteByte(0)
			.WriteByte(0)
			.WriteByte(cell)
			.WriteUInt32(Unsigned(points))
			.WriteUInt32(Unsigned(rolls));
		return packetWriter.ToArray();
	}

	public static byte[] Roll(byte result, int level, int rolls)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(209).WriteByte(result).WriteByte(0)
			.WriteByte(0)
			.WriteByte(0)
			.WriteByte(Math.Clamp(level, 0, 255))
			.WriteUInt32(Unsigned(rolls));
		return packetWriter.ToArray();
	}

	public static byte[] Decide(byte result, RefineItemRequest request, int level, uint recordValue)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(211).WriteByte(result).WriteWord(request.ItemId)
			.WriteByte(request.Cell)
			.WriteByte(Math.Clamp(level, 0, 255))
			.WriteUInt32(recordValue);
		return packetWriter.ToArray();
	}

	public static byte[] Rolls(int rolls)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(230).WriteUInt32(0u).WriteUInt32(Unsigned(rolls));
		return packetWriter.ToArray();
	}

	public static byte[] Decompose(byte result, byte cell)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(318).WriteByte(result).WriteByte(0)
			.WriteByte(0)
			.WriteByte(cell)
			.WriteUInt32(0u);
		return packetWriter.ToArray();
	}

	public static byte[] Develop(byte result)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(317).WriteByte(result);
		return packetWriter.ToArray();
	}

	public static byte[] Materials(byte result, int[] totals, int[] gained)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(316).WriteByte(result);
		for (int i = 0; i < DecomposeRules.Materials.Length; i++)
		{
			packetWriter.WriteUInt32(Unsigned((i < totals.Length) ? totals[i] : 0));
		}
		packetWriter.WriteUInt32(0u);
		for (int j = 0; j < DecomposeRules.Materials.Length; j++)
		{
			packetWriter.WriteUInt32(Unsigned((j < gained.Length) ? gained[j] : 0));
		}
		return packetWriter.ToArray();
	}

	private static uint Unsigned(int value)
	{
		return (uint)Math.Max(0, value);
	}
}
