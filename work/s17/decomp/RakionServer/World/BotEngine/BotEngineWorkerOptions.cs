using System;

namespace RakionServer.World.BotEngine;

internal sealed record BotEngineWorkerOptions(string HostPath, string ClientRoot, TimeSpan StartupTimeout, TimeSpan ShutdownTimeout);
