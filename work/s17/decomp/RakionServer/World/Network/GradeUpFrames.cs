using System;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class GradeUpFrames
{
	public static byte[] Result(byte result, GradeUpRequest request, ItemGrade grade, byte[] addedOptions)
	{
		int num = Math.Min(addedOptions.Length / 2, 6);
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(204).WriteByte(result).WriteByte(request.TargetCell)
			.WriteWord(request.TargetId)
			.WriteByte(request.ToolCell)
			.WriteWord(request.ToolId)
			.WriteByte(grade.Grade)
			.WriteByte(num)
			.WriteByte(grade.Bless);
		for (int i = 0; i < num * 2; i++)
		{
			packetWriter.WriteByte(addedOptions[i]);
		}
		return packetWriter.ToArray();
	}
}
