namespace RakionServer.World.Domain;

public readonly record struct BotCombatHit(PlayerRec BotRecord, uint HitSequence, bool Died);
