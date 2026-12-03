using System.Diagnostics.CodeAnalysis;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record RoomCreationOptions
{
	public required string Name { get; init; }

	public string Password { get; init; } = "";


	public string Description { get; init; } = "";


	public byte MapId { get; init; }

	public byte Mode { get; init; }

	public byte Rounds { get; init; } = 1;


	public ushort DurationSeconds { get; init; } = 432;


	public byte FragLimit { get; init; }

	public byte MinLevel { get; init; } = 1;


	public byte MaxLevel { get; init; } = 99;


	public byte LevelRangeCode { get; init; }

	public byte? CapacityOverride { get; init; }

	public bool Searchable { get; init; } = true;


	public byte Capacity
	{
		get
		{
			switch (CapacityOverride)
			{
			default:
				if (Mode != 0)
				{
					return 12;
				}
				return 8;
			case 1:
			case 2:
			case 3:
			case 4:
			case 5:
			case 6:
			case 7:
			case 8:
			case 9:
			case 10:
			case 11:
			case 12:
			case 13:
			case 14:
			case 15:
			case 16:
			case 17:
			case 18:
			case 19:
			case 20:
				return CapacityOverride.Value;
			}
		}
	}

	[CompilerGenerated]
	[SetsRequiredMembers]
	private RoomCreationOptions(RoomCreationOptions original)
	{
		Name = original.Name;
		Password = original.Password;
		Description = original.Description;
		MapId = original.MapId;
		Mode = original.Mode;
		Rounds = original.Rounds;
		DurationSeconds = original.DurationSeconds;
		FragLimit = original.FragLimit;
		MinLevel = original.MinLevel;
		MaxLevel = original.MaxLevel;
		LevelRangeCode = original.LevelRangeCode;
		CapacityOverride = original.CapacityOverride;
		Searchable = original.Searchable;
	}

	public RoomCreationOptions()
	{
	}
}
