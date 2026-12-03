namespace RakionServer.World.Database;

public enum CharacterCreateStatus : byte
{
	Success,
	Failed,
	SlotOccupied,
	InvalidClass,
	DuplicateName,
	DualistLevelRequired
}
