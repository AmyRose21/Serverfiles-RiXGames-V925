namespace RakionServer.World.Domain;

public readonly record struct RequestGateResult(RequestGateAction Action, ushort Code = 0)
{
	public bool Allowed => Action == RequestGateAction.Allow;
}
