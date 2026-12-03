using RakionServer.World.Domain;

namespace RakionServer.World.BotEngine;

internal readonly record struct BotEngineIntent(BotEngineAim Aim, BotEngineInput Input, byte TargetSeat, BotControls Controls);
