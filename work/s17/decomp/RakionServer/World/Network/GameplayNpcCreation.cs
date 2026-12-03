namespace RakionServer.World.Network;

public readonly record struct GameplayNpcCreation(GameplayNpcCreationKind Kind, uint Sequence, byte SourceSeat, byte OwnerOrHostSeat, byte NpcOrTeamIndex, ushort EntityField, GameplayEntityPlacement Placement, int InitBlobOffset, int InitBlobLength);
