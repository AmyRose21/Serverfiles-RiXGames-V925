using System.Net;
using System.Net.Sockets;

namespace RakionServer.World.CharSelect;

public static class Login925Endpoints
{
	public static IPAddress Relay(IPAddress? configured, IPAddress? tcpLocal)
	{
		if (configured != null && configured.AddressFamily == AddressFamily.InterNetwork)
		{
			return configured;
		}
		if (tcpLocal == null)
		{
			return IPAddress.Loopback;
		}
		IPAddress iPAddress = (tcpLocal.IsIPv4MappedToIPv6 ? tcpLocal.MapToIPv4() : tcpLocal);
		if (iPAddress.AddressFamily != AddressFamily.InterNetwork || iPAddress.Equals(IPAddress.Any))
		{
			return IPAddress.Loopback;
		}
		return iPAddress;
	}

	public static BuddyEndpoint Buddy(BuddyEndpoint configured, IPAddress relay)
	{
		if (!IPAddress.TryParse(configured.Ip, out IPAddress address) || !IPAddress.IsLoopback(address) || IPAddress.IsLoopback(relay))
		{
			return configured;
		}
		return configured with
		{
			Ip = relay.ToString()
		};
	}
}
