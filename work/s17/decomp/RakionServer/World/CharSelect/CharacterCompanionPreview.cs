namespace RakionServer.World.CharSelect;

public sealed record CharacterCompanionPreview
{
	public byte Slot { get; init; }

	public uint ItemId { get; init; }

	public ushort Level { get; init; }

	public uint Serial { get; init; }

	public byte SerialType { get; init; }
}
