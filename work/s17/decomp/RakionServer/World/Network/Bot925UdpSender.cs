using System;
using System.Collections.Generic;
using System.Net;
using System.Net.Sockets;
using System.Threading;

namespace RakionServer.World.Network;

public sealed class Bot925UdpSender : IDisposable
{
	private const uint FirstSequence = 1073741824u;

	private readonly Action<IPEndPoint, byte[]> _send;

	private readonly Socket? _socket;

	private uint _sequence = 1073741823u;

	public Bot925UdpSender(Action<IPEndPoint, byte[]> send)
	{
		_send = send;
	}

	public static Bot925UdpSender Bind()
	{
		Socket socket = new Socket(AddressFamily.InterNetwork, SocketType.Dgram, ProtocolType.Udp);
		try
		{
			socket.Bind(new IPEndPoint(IPAddress.Loopback, 1183));
		}
		catch
		{
			socket.Dispose();
			throw;
		}
		return new Bot925UdpSender(socket);
	}

	private Bot925UdpSender(Socket socket)
	{
		Socket socket2 = socket;
		base._002Ector();
		_socket = socket2;
		_send = delegate(IPEndPoint target, byte[] datagram)
		{
			socket2.SendTo(datagram, target);
		};
	}

	public void Send(IReadOnlyList<IPEndPoint> targets, byte seat, byte[] tunnelBody)
	{
		uint sequence = Interlocked.Increment(ref _sequence);
		byte[] arg = Engine925Datagram.Seal(Engine925Datagram.FromTunnelBody(tunnelBody, sequence, seat));
		foreach (IPEndPoint target in targets)
		{
			_send(target, arg);
		}
	}

	public void Dispose()
	{
		_socket?.Dispose();
	}
}
