using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record Enchant20Config(EventSwitch Switch) : IEventSwitchConfig
{
	public static readonly Enchant20Config Off = new Enchant20Config(EventSwitch.Off);

	[CompilerGenerated]
	private Enchant20Config(Enchant20Config original)
	{
		Switch = original.Switch;
	}
}
