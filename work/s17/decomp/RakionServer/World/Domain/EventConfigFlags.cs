namespace RakionServer.World.Domain;

public readonly record struct EventConfigFlags(bool Letters, bool OnePlusOne, bool Referrer, bool KillCount, bool EventTicket, bool SuperMode, bool PlayReward = false)
{
	public static EventConfigFlags LettersOnly(bool letters)
	{
		return new EventConfigFlags(letters, OnePlusOne: false, Referrer: false, KillCount: false, EventTicket: false, SuperMode: false);
	}
}
