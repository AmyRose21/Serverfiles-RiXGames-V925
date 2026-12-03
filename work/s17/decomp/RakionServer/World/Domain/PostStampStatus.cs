namespace RakionServer.World.Domain;

public enum PostStampStatus : byte
{
	Sent = 0,
	Failed = 1,
	LevelTooLow = 2,
	ItemNotPostable = 3,
	WrongStamp = 4,
	NoSuchUser = 5,
	DailyLimit = 14
}
