using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public readonly record struct ServerDeathEvent(byte AttackerSeat, byte VictimSeat, uint Sequence, BotVector Direction);
