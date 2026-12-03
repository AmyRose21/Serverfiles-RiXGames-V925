using RakionServer.Common;

namespace RakionServer.World.Network;

public static class FieldChatFrames
{
	public static byte[] Message(byte senderSeat, string text)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteByte(senderSeat).WriteCString(text);
		return packetWriter.ToArray();
	}
}
