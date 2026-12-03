namespace RakionServer.World.Database;

public enum CharacterDeleteResult : byte
{
	Success,
	Failed,
	NotFound,
	TooYoung,
	ClanAuthority,
	InvalidKey,
	InvalidEmail,
	DeleteKeySent,
	ClanMaster,
	ActiveCharacter
}
