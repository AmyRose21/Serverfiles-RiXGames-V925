using System;

namespace RakionServer.World.BotEngine;

internal sealed class BotEngineException : Exception
{
	public BotEngineProtocol.MessageType MessageType { get; }

	public BotEngineProtocol.Status Status { get; }

	public BotEngineException(BotEngineProtocol.MessageType messageType, BotEngineProtocol.Status status)
	{
		MessageType = messageType;
		Status = status;
		base._002Ector($"Bot Engine Host recusou {messageType}: {status}.");
	}
}
