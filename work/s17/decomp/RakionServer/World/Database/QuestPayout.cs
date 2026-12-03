using System.Collections.Generic;
using RakionServer.World.Domain;

namespace RakionServer.World.Database;

public sealed record QuestPayout(CharacterProgressionState Before, CharacterProgressionState After, uint Gold, IReadOnlyList<QuestPresent> Presents);
