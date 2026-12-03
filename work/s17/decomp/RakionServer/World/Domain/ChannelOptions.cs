namespace RakionServer.World.Domain;

public sealed record ChannelOptions
{
	public string Name { get; init; } = "";


	public string Password { get; init; } = "";


	public byte Type { get; init; }

	public byte Capacity { get; init; } = 100;


	public bool Special { get; init; }

	public bool ManagedOwner { get; init; }
}
