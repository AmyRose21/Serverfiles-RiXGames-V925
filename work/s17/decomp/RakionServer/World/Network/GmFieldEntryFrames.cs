using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class GmFieldEntryFrames
{
	public static byte[] Response(GmFieldEntrySnapshot snapshot)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(9).WriteByte((int)snapshot.Status).WriteWord(snapshot.FieldId);
		if (snapshot.Status == GmFieldEntryStatus.Success)
		{
			packetWriter.WriteCString(snapshot.RoomName).WriteCString(snapshot.CreatorCharacter);
		}
		return packetWriter.ToArray();
	}
}
