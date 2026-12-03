namespace RakionServer.World.Domain;

public readonly record struct BotHumanCombatHit(PlayerRec HumanRecord, uint HitSequence, PlayerDamageResult Damage);
