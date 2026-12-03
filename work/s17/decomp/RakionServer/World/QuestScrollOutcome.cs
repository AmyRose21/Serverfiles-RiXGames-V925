using RakionServer.World.Domain;

namespace RakionServer.World;

public readonly record struct QuestScrollOutcome(byte Status, ActiveQuest? Quest = null);
