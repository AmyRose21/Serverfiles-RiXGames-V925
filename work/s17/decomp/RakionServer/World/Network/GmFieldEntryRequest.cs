using RakionServer.Common;

namespace RakionServer.World.Network;

public readonly record struct GmFieldEntryRequest(ushort FieldId)
{
	public static bool TryParse(byte[] payload, out GmFieldEntryRequest request)
	{
		request = default(GmFieldEntryRequest);
		if (payload.Length < 2)
		{
			return false;
		}
		request = new GmFieldEntryRequest(new PacketReader(payload).UInt16());
		return true;
	}
}
