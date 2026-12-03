using System;
using System.Runtime.CompilerServices;

namespace RakionServer.World.Domain;

public sealed record ItemGrade(byte Grade, byte Bless, byte[] Options)
{
	public static ItemGrade Default => new ItemGrade(1, 0, new byte[12]);

	public bool IsDefault
	{
		get
		{
			if (Grade <= 1 && Bless == 0)
			{
				return Array.TrueForAll(Options, (byte b) => b == 0);
			}
			return false;
		}
	}

	public const int OptionSlots = 6;

	[CompilerGenerated]
	private ItemGrade(ItemGrade original)
	{
		Grade = original.Grade;
		Bless = original.Bless;
		Options = original.Options;
	}
}
