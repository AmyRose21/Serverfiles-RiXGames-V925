using System;
using System.Net;
using System.Net.Sockets;
using System.Threading;
using System.Threading.Tasks;
using RakionServer.Common;

namespace RakionServer.World.Network;

public sealed class BrokerLink
{
	public readonly record struct Stats(int MaxUser, int CurUser, int MaxRoom, int CurRoom);

	private readonly WorldConfig _cfg;

	private readonly Func<Stats> _stats;

	private readonly Func<IPEndPoint, byte[], byte[]?>? _udpPort1Handshake;

	private readonly string _code;

	private readonly Random _rnd = new Random();

	private Socket? _udp;

	private CancellationTokenSource? _cts;

	private readonly byte[] _rx = new byte[8192];

	public BrokerLink(WorldConfig cfg, Func<Stats> stats, Func<IPEndPoint, byte[], byte[]?>? udpPort1Handshake = null, string code = "")
	{
		_cfg = cfg;
		_stats = stats;
		_udpPort1Handshake = udpPort1Handshake;
		_code = code;
	}

	public void Start()
	{
		_cts = new CancellationTokenSource();
		_udp = new Socket(AddressFamily.InterNetwork, SocketType.Dgram, ProtocolType.Udp);
		_udp.Bind(new IPEndPoint(_cfg.ListenAddress, _cfg.Port));
		Log.Ok("broker", "IPC UDP disponible en el puerto {0}", _cfg.Port);
		Task.Run(() => ReceiveLoopAsync(_cts.Token));
		Task.Run(() => HeartbeatLoopAsync(_cts.Token));
		AnnounceAll();
	}

	public void Stop()
	{
		try
		{
			_cts?.Cancel();
		}
		catch
		{
		}
		try
		{
			_udp?.Close();
		}
		catch
		{
		}
	}

	public void AnnounceAll()
	{
		foreach (var (ip, port) in _cfg.Brokers)
		{
			SendServerInfo(ip, port);
		}
	}

	private async Task HeartbeatLoopAsync(CancellationToken ct)
	{
		while (!ct.IsCancellationRequested)
		{
			try
			{
				await Task.Delay(TimeSpan.FromSeconds(5L), ct);
			}
			catch (OperationCanceledException)
			{
				break;
			}
			AnnounceAll();
		}
	}

	private async Task ReceiveLoopAsync(CancellationToken ct)
	{
		IPEndPoint any = new IPEndPoint(IPAddress.Any, 0);
		while (!ct.IsCancellationRequested && _udp != null)
		{
			SocketReceiveFromResult socketReceiveFromResult;
			try
			{
				socketReceiveFromResult = await _udp.ReceiveFromAsync(_rx, SocketFlags.None, any, ct);
			}
			catch (OperationCanceledException)
			{
				break;
			}
			catch (SocketException)
			{
				continue;
			}
			catch (ObjectDisposedException)
			{
				break;
			}
			if (socketReceiveFromResult.ReceivedBytes < 4)
			{
				continue;
			}
			byte[] array = new byte[socketReceiveFromResult.ReceivedBytes];
			Buffer.BlockCopy(_rx, 0, array, 0, socketReceiveFromResult.ReceivedBytes);
			if (array.Length >= 23 && array[0] == 1 && array[1] == 2)
			{
				EchoGameplayUdp(array, (IPEndPoint)socketReceiveFromResult.RemoteEndPoint);
				continue;
			}
			if (!string.IsNullOrEmpty(_code))
			{
				IpcCodec.Decode(array, _code);
			}
			try
			{
				HandlePacket(array, (IPEndPoint)socketReceiveFromResult.RemoteEndPoint);
			}
			catch (Exception ex4)
			{
				Log.Error("broker", "IPC recv: {0}", ex4.Message);
			}
		}
	}

	private void EchoGameplayUdp(byte[] packet, IPEndPoint from)
	{
		byte[] array = _udpPort1Handshake?.Invoke(from, packet);
		if (array == null)
		{
			return;
		}
		try
		{
			_udp.SendTo(array, from);
		}
		catch (Exception ex)
		{
			Log.Debug("broker", "echo udp port1: {0}", ex.Message);
		}
	}

	private void HandlePacket(byte[] data, IPEndPoint from)
	{
		if (data.Length < 7 || !IpcCodec.VerifyCrc(data))
		{
			Log.Debug("broker", "UDP no-IPC descartado ({0}B de {1})", data.Length, from);
			return;
		}
		PacketReader packetReader = new PacketReader(data);
		packetReader.UInt16();
		packetReader.Byte();
		byte b = packetReader.Byte();
		if (b == 0)
		{
			Log.Debug("broker", "RequestServerInfo de {0} — respondiendo", from);
			SendServerInfo(from.Address.ToString(), from.Port);
		}
		else
		{
			Log.Debug("broker", "IPC cmd desconocido {0} de {1}", b, from);
		}
	}

	private void SendServerInfo(string ip, int port)
	{
		Stats stats = _stats();
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(257);
		packetWriter.WriteByte(_rnd.Next(1, 250));
		packetWriter.WriteByte(2);
		packetWriter.WriteWord(9);
		packetWriter.WriteByte(_cfg.ServerId);
		packetWriter.WriteWord(stats.MaxRoom);
		packetWriter.WriteWord(stats.CurRoom);
		packetWriter.WriteWord(stats.MaxUser);
		packetWriter.WriteWord(stats.CurUser);
		packetWriter.AddCrc();
		SendRaw(ip, port, packetWriter.ToArray());
		Log.Debug("broker", "ServerInfo -> {0}:{1} (users {2}/{3}, salas {4}/{5})", ip, port, stats.CurUser, stats.MaxUser, stats.CurRoom, stats.MaxRoom);
	}

	private void SendRaw(string ip, int port, byte[] data)
	{
		if (!string.IsNullOrEmpty(_code))
		{
			IpcCodec.Encode(data, _code);
		}
		try
		{
			_udp?.SendTo(data, new IPEndPoint(IPAddress.Parse(ip), port));
		}
		catch (Exception ex)
		{
			Log.Error("broker", "SendRaw {0}:{1}: {2}", ip, port, ex.Message);
		}
	}
}
