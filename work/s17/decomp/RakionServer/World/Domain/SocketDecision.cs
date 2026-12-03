namespace RakionServer.World.Domain;

public readonly record struct SocketDecision(byte Result, ushort Value, ushort Expected)
{
	public bool ChangesSocket => Result == 0;
}
