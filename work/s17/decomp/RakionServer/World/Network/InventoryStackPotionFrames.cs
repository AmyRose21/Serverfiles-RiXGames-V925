using RakionServer.Common;

namespace RakionServer.World.Network;

public static class InventoryStackPotionFrames
{
	public static byte[] Result(byte status)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(115).WriteByte(status);
		return packetWriter.ToArray();
	}
}
