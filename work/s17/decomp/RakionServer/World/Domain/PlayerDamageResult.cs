namespace RakionServer.World.Domain;

public readonly record struct PlayerDamageResult(int Damage, int RemainingHp, int RemainingAp, bool Died);
