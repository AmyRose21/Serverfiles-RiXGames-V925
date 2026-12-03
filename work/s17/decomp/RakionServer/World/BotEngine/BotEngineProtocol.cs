using System;

namespace RakionServer.World.BotEngine;

internal static class BotEngineProtocol
{
	[Flags]
	public enum Capability : uint
	{
		EngineBootstrap = 1u,
		NativeWorld = 2u,
		NativePlayerSources = 4u,
		NativeSnapshots = 8u,
		NativeInputs = 0x10u,
		NativeTargeting = 0x20u,
		NativeLifecycle = 0x40u,
		NativeDamageReactions = 0x80u
	}

	public enum MessageType : ushort
	{
		Hello = 1,
		LoadField,
		Ping,
		Shutdown,
		AddBot,
		Tick,
		Snapshot,
		Input,
		Aim,
		Lifecycle,
		DamageReaction
	}

	public enum Status : uint
	{
		Success,
		InvalidFrame,
		UnsupportedVersion,
		InvalidState,
		EngineFailure,
		BadRequest,
		UnsupportedMessage
	}

	public const uint Magic = 1212305999u;

	public const ushort Version = 7;

	public const ushort ResponseFlag = 32768;

	public const int HeaderSize = 20;

	public const int MaximumPayloadSize = 4096;

	public const int WorldNameCapacity = 260;

	public const int LoadFieldRequestSize = 268;

	public const int AddBotRequestSize = 52;

	public const int SnapshotResponseSize = 36;
}
