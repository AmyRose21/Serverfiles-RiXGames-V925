using System;
using System.Linq;
using System.Net;
using System.Net.NetworkInformation;

namespace RakionServer.World.Network;

public static class UdpPeerAddress925
{
	public static bool SameHost(IPAddress tcp, IPAddress udp)
	{
		return SameHost(tcp, udp, IsThisMachine);
	}

	public static bool SameHost(IPAddress tcp, IPAddress udp, Func<IPAddress, bool> isThisMachine)
	{
		tcp = Normalize(tcp);
		udp = Normalize(udp);
		if (!tcp.Equals(udp))
		{
			if (isThisMachine(tcp))
			{
				return isThisMachine(udp);
			}
			return false;
		}
		return true;
	}

	public static IPEndPoint Advertised(IPAddress tcp, IPEndPoint observed, IPEndPoint advertised)
	{
		if (!SameHost(tcp, advertised.Address))
		{
			return observed;
		}
		return advertised;
	}

	public static bool IsThisMachine(IPAddress address)
	{
		IPAddress address2 = address;
		address2 = Normalize(address2);
		if (IPAddress.IsLoopback(address2))
		{
			return true;
		}
		try
		{
			return NetworkInterface.GetAllNetworkInterfaces().SelectMany((NetworkInterface nic) => nic.GetIPProperties().UnicastAddresses).Any((UnicastIPAddressInformation unicast) => Normalize(unicast.Address).Equals(address2));
		}
		catch (NetworkInformationException)
		{
			return false;
		}
	}

	private static IPAddress Normalize(IPAddress address)
	{
		if (!address.IsIPv4MappedToIPv6)
		{
			return address;
		}
		return address.MapToIPv4();
	}
}
