using System;
using System.Collections.Generic;
using RakionServer.Common;

namespace RakionServer.World.Network;

public static class ProgressionResponseBodies
{
	public const int LevelUpLength = 3;

	public const int FieldLevelsLength = 5;

	public static byte[] LevelUp(byte level, ushort levelPoints)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteByte(level).WriteWord(levelPoints);
		return packetWriter.ToArray();
	}

	public static byte[] FieldLevels(byte seat, byte playerLevel, IReadOnlyList<byte> cellLevels)
	{
		if (cellLevels.Count != 3)
		{
			throw new ArgumentException("La instantánea requiere tres niveles de criaturas.", "cellLevels");
		}
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteByte(seat).WriteByte(playerLevel);
		foreach (byte cellLevel in cellLevels)
		{
			packetWriter.WriteByte(cellLevel);
		}
		return packetWriter.ToArray();
	}
}
