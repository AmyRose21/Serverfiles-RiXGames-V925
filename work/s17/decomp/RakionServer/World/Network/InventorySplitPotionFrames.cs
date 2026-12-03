using RakionServer.Common;

namespace RakionServer.World.Network;

public static class InventorySplitPotionFrames
{
	public static byte[] Result(byte status, byte cell)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(302).WriteByte(status).WriteByte(cell);
		return packetWriter.ToArray();
	}
}
