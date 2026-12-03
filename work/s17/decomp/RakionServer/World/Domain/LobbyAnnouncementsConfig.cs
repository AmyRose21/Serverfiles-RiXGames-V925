using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed record LobbyAnnouncementsConfig(bool Enabled, int Minutes, int RepeatSeconds, string Sender, IReadOnlyList<string> Messages);
