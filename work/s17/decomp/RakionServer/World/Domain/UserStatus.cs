namespace RakionServer.World.Domain;

public static class UserStatus
{
	public const byte Disconnected = 0;

	public const byte Connected = 1;

	public const byte LoggedIn = 2;

	public const byte ChannelList = 3;

	public const byte Lobby = 4;

	public const byte LobbyGm = 5;

	public const byte FieldLobby = 2;

	public const byte InField = 3;
}
