using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class WhisperLocationProtocol
{
	public static byte[] Whisper(string sender, string text)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(22).WriteByte(0).WriteCString(sender)
			.WriteCString(text);
		return packetWriter.ToArray();
	}

	public static byte[] WhisperNotFound()
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(22).WriteByte(1);
		return packetWriter.ToArray();
	}

	public static byte[] WhereAmI(byte serverId, WorldLocation location)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(23).WriteByte(serverId).WriteByte(location.Kind)
			.WriteWord(location.Id);
		return packetWriter.ToArray();
	}

	public static byte[] WhereAreYou(string name, WorldLocation location)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(24).WriteByte(0).WriteCString(name)
			.WriteByte(location.Kind)
			.WriteWord(location.Id);
		return packetWriter.ToArray();
	}

	public static byte[] WhereAreYouNotFound(string name)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(24).WriteByte(1).WriteCString(name);
		return packetWriter.ToArray();
	}
}
