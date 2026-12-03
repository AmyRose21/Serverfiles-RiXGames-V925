using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public readonly record struct StageDropClaimRequest(uint Id)
{
	public static bool TryParse(ReadOnlySpan<byte> payload, out StageDropClaimRequest request)
	{
		request = default(StageDropClaimRequest);
		if (payload.Length < 4)
		{
			return false;
		}
		request = new StageDropClaimRequest(BinaryPrimitives.ReadUInt32LittleEndian(payload));
		return true;
	}
}
