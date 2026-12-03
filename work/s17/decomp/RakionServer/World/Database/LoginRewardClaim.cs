using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public sealed record LoginRewardClaim(bool Claimed, LoginPrize Prize, LoginGauge Gauge, uint Gold, uint EventPoints);
