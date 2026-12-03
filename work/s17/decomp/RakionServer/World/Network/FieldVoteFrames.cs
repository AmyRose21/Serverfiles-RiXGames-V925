using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class FieldVoteFrames
{
	public static byte[] OpenBody(byte targetSeat, string reason)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteByte(targetSeat).WriteCString(reason);
		return packetWriter.ToArray();
	}

	public static byte[] ResultBody(FieldVoteFinal result)
	{
		return new byte[7] { 0, result.Result, result.Eligible, result.Yes, result.No, result.Abstain, result.TargetSeat };
	}

	public static byte[] Status(FieldVoteStatus status)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(95).WriteByte((int)status);
		return packetWriter.ToArray();
	}
}
