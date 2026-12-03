using System;

namespace RakionServer.World.Domain;

[Flags]
public enum BotControls : byte
{
	None = 0,
	W = 1,
	A = 2,
	S = 4,
	D = 8,
	Space = 0x10,
	Attack = 0x20
}
