using System;

namespace RakionServer.World.BotEngine;

[Flags]
internal enum BotEngineInput : uint
{
	None = 0u,
	Forward = 1u,
	Backward = 2u,
	Left = 4u,
	Right = 8u,
	Jump = 0x10u,
	PrimaryAttack = 0x20u
}
