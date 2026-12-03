using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public readonly record struct RCashRedeemResult(bool Success, RCashReward Reward = default(RCashReward));
