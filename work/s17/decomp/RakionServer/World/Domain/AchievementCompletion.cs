using System;

namespace RakionServer.World.Domain;

public readonly record struct AchievementCompletion(bool Sub, int Id, DateTime CompletedAt);
