using RakionServer.Common;

namespace RakionServer.World.Network;

public static class SocketFrames
{
	public const ushort Opcode = 187;

	public static byte[] Result(byte result, SocketRequest request, ushort value)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(187).WriteByte(result).WriteByte(request.TargetSlot)
			.WriteByte(request.Index)
			.WriteByte(request.ToolSlot)
			.WriteWord(value);
		return packetWriter.ToArray();
	}
}
