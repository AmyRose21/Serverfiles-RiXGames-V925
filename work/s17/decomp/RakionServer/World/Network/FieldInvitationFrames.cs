using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class FieldInvitationFrames
{
	public static byte[] Notification(ushort inviterSlot, string inviterName, ushort fieldRef, Field field)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(114).WriteWord(inviterSlot).WriteCString(inviterName)
			.WriteWord(fieldRef)
			.WriteByte(field.MapId)
			.WriteByte(field.Mode)
			.WriteByte(field.MinLevel)
			.WriteByte(field.MaxLevel)
			.WriteByte(field.LevelRangeCode)
			.WriteByte(field.MaxRounds)
			.WriteWord(field.RoundDurationSec)
			.WriteCString(field.Name)
			.WriteCString(field.Description);
		return packetWriter.ToArray();
	}
}
