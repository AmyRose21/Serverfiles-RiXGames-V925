using RakionServer.World.Domain;

namespace RakionServer.World;

public readonly record struct GamePointTarget(Field Field, PlayerRec Player, byte Seat);
