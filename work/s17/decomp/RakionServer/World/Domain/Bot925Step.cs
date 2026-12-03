namespace RakionServer.World.Domain;

public readonly record struct Bot925Step(BotVector Position, float Heading, BotControls Controls, bool Attack);
