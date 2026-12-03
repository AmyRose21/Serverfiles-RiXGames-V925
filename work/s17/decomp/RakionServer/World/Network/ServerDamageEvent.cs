using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public readonly record struct ServerDamageEvent(byte AttackerSeat, byte VictimSeat, uint Sequence, int Damage, BotVector Direction);
