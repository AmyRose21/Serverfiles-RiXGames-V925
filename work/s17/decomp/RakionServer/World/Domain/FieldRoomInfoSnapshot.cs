namespace RakionServer.World.Domain;

public sealed record FieldRoomInfoSnapshot
{
	public ushort Id { get; init; }

	public byte Status { get; init; }

	public string CreatorCharacter { get; init; } = string.Empty;


	public string MasterCharacter { get; init; } = string.Empty;


	public string Title { get; init; } = string.Empty;


	public string Password { get; init; } = string.Empty;


	public byte MinLevel { get; init; }

	public byte MaxLevel { get; init; }

	public byte Basic { get; init; }

	public byte Map { get; init; }

	public byte Mode { get; init; }

	public byte Boss { get; init; }

	public uint Tunneling { get; init; }

	public byte OnVote { get; init; }

	public byte VotePosition { get; init; }

	public byte BanSlot { get; init; }

	public FieldRoomInfoSlotSnapshot[] Slots { get; init; } = EmptySlots();


	public static FieldRoomInfoSnapshot Empty(ushort id)
	{
		return new FieldRoomInfoSnapshot
		{
			Id = id
		};
	}

	public static FieldRoomInfoSnapshot From(Field field)
	{
		FieldRoomInfoSlotSnapshot[] array = new FieldRoomInfoSlotSnapshot[field.Slots.Length];
		for (int i = 0; i < array.Length; i++)
		{
			PlayerRec playerRec = field.Slots[i];
			array[i] = new FieldRoomInfoSlotSnapshot(playerRec.Session?.Slot ?? 0, playerRec.State, playerRec.Session?.SubStatus ?? 0, playerRec.VoteState);
		}
		return new FieldRoomInfoSnapshot
		{
			Id = checked((ushort)field.Id),
			Status = field.State,
			CreatorCharacter = field.CreatorCharacterName,
			MasterCharacter = ((field.MasterSlot < 0 || field.MasterSlot >= field.Slots.Length) ? string.Empty : (field.Slots[field.MasterSlot].Session?.CharName ?? string.Empty)),
			Title = field.Name,
			Password = field.Password,
			MinLevel = field.MinLevel,
			MaxLevel = field.MaxLevel,
			Basic = field.LevelRangeCode,
			Map = field.MapId,
			Mode = field.Mode,
			Boss = (byte)((field.MasterSlot >= 0) ? checked((byte)field.MasterSlot) : 0),
			Tunneling = (field.HasTunnelingClient ? 1u : 0u),
			OnVote = (field.VoteActive ? ((byte)1) : ((byte)0)),
			VotePosition = field.VotePenaltySlot,
			BanSlot = field.VoteTargetSeat,
			Slots = array
		};
	}

	private static FieldRoomInfoSlotSnapshot[] EmptySlots()
	{
		return new FieldRoomInfoSlotSnapshot[20];
	}
}
