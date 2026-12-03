using System;
using RakionServer.Common;

namespace RakionServer.World.Network;

public static class GamePointResultFrames
{
	public const ushort MessageType = 10;

	public const int BodyLength = 60;

	public static byte[] Build(GamePointResultSnapshot snapshot)
	{
		if (snapshot.Cells.Count != 3)
		{
			throw new ArgumentException("El resultado requiere exactamente tres espacios de criaturas.", "snapshot");
		}
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteInt32(snapshot.FieldHandle);
		packetWriter.WriteUInt32(snapshot.AwardedGold);
		packetWriter.WriteInt32(snapshot.FieldSecondary);
		packetWriter.WriteByte(snapshot.Progression.Level);
		packetWriter.WriteUInt32((uint)Math.Clamp(snapshot.Progression.Exp, 0L, 4294967295L));
		packetWriter.WriteUInt32(snapshot.Win);
		packetWriter.WriteUInt32(snapshot.Lose);
		packetWriter.WriteUInt32(snapshot.Draw);
		packetWriter.WriteWord(snapshot.Progression.LevelPoint);
		foreach (GamePointCellState cell in snapshot.Cells)
		{
			packetWriter.WriteUInt32(cell.ItemHandle);
		}
		foreach (GamePointCellState cell2 in snapshot.Cells)
		{
			packetWriter.WriteByte(cell2.Level);
		}
		foreach (GamePointCellState cell3 in snapshot.Cells)
		{
			packetWriter.WriteUInt32(cell3.Exp);
		}
		packetWriter.WriteByte(0).WriteByte(0);
		byte[] array = packetWriter.ToArray();
		if (array.Length != 60)
		{
			throw new InvalidOperationException("Layout 0x0A no válido.");
		}
		return array;
	}
}
