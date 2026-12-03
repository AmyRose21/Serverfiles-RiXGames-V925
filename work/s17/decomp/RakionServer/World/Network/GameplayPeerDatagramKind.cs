namespace RakionServer.World.Network;

public enum GameplayPeerDatagramKind
{
	ApplicationReliablePush,
	ApplicationReliableAck,
	AddressUpdate,
	TransportAck,
	BadPingStatus,
	ReliableMessage
}
