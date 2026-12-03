using System;
using System.Collections.Concurrent;
using System.Net;
using System.Net.Sockets;
using System.Threading;
using System.Threading.Tasks;
using RakionServer.Common;
using RakionServer.World.CharSelect;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public sealed class UdpGameplay
{
	private const int NativeRelayRateFactor = 4;

	public const int MaxPacket = 1200;

	private const byte GameplayFeedbackOp0 = 21;

	private const byte GameplayFeedbackOp1 = 131;

	private const byte DefaultGameplayState = 10;

	private readonly WorldServer _world;

	private readonly int _port;

	private readonly bool _relayCompatibilityEnabled;

	private readonly UdpRelayLimiterRegistry _relayLimits;

	private readonly UdpRelayLimiterRegistry _nativeRelayLimits;

	private Socket? _sock;

	private CancellationTokenSource? _cts;

	private readonly byte[] _rx;

	private const ushort RelayRegistrationTarget = 65534;

	private const int MaxLoggedRelayPairs = 4096;

	private readonly ConcurrentDictionary<IPAddress, Blowfish925> _relayCiphers;

	private readonly ConcurrentDictionary<ushort, (uint SessionKey, IPEndPoint Endpoint)> _relayEndpoints;

	private readonly ConcurrentDictionary<(ushort, ushort), byte> _relayPairsLogged;

	public UdpGameplay(WorldServer world, int port, bool relayCompatibilityEnabled, int relayPacketsPerSecond, int relayBurst)
	{
		_world = world;
		_port = port;
		_relayCompatibilityEnabled = relayCompatibilityEnabled;
		_relayLimits = new UdpRelayLimiterRegistry(relayPacketsPerSecond, relayBurst);
		_nativeRelayLimits = new UdpRelayLimiterRegistry(relayPacketsPerSecond * 4, relayBurst * 4);
		_rx = new byte[2048];
		_relayCiphers = new ConcurrentDictionary<IPAddress, Blowfish925>();
		_relayEndpoints = new ConcurrentDictionary<ushort, (uint, IPEndPoint)>();
		_relayPairsLogged = new ConcurrentDictionary<(ushort, ushort), byte>();
		base._002Ector();
	}

	public void Start()
	{
		_cts = new CancellationTokenSource();
		_sock = new Socket(AddressFamily.InterNetwork, SocketType.Dgram, ProtocolType.Udp);
		_sock.SetSocketOption(SocketOptionLevel.Socket, SocketOptionName.ReuseAddress, optionValue: true);
		if (OperatingSystem.IsWindows())
		{
			_sock.IOControl(-1744830452, new byte[1], null);
		}
		_sock.Bind(new IPEndPoint(_world.Config.ListenAddress, _port));
		Log.Ok("udp", "gameplay UDP Escuchando en el puerto {0}; relay compatible={1}", _port, _relayCompatibilityEnabled);
		Task.Run(() => RecvLoopAsync(_cts.Token));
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
			_sock?.Close();
		}
		catch
		{
		}
	}

	private async Task RecvLoopAsync(CancellationToken ct)
	{
		IPEndPoint any = new IPEndPoint(IPAddress.Any, 0);
		while (!ct.IsCancellationRequested && _sock != null)
		{
			SocketReceiveFromResult socketReceiveFromResult;
			try
			{
				socketReceiveFromResult = await _sock.ReceiveFromAsync(_rx, SocketFlags.None, any, ct);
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
			int receivedBytes = socketReceiveFromResult.ReceivedBytes;
			if (receivedBytes > 0 && receivedBytes <= 1200)
			{
				IPEndPoint from = (IPEndPoint)socketReceiveFromResult.RemoteEndPoint;
				byte[] array = new byte[receivedBytes];
				Buffer.BlockCopy(_rx, 0, array, 0, receivedBytes);
				try
				{
					Process(from, array);
				}
				catch (Exception ex4)
				{
					Log.Error("udp", "process: {0}", ex4.Message);
				}
			}
		}
	}

	public void SendGameplayDatagram(IPEndPoint to, byte[] datagram)
	{
		try
		{
			_sock?.SendTo(datagram, to);
		}
		catch (Exception ex)
		{
			Log.Debug("udp", "bot datagram {0}: {1}", to, ex.Message);
		}
	}

	public void SendBotGameplay(PlayerRec target, byte[] datagram)
	{
		ClientSession session = target.Session;
		if (session == null || !target.Occupied)
		{
			return;
		}
		if (target.UsesTunneling)
		{
			byte[] array = GameplayActionDatagram.BuildTunnelPayload(datagram);
			using PacketWriter packetWriter = new PacketWriter();
			packetWriter.WriteWord((ushort)array.Length);
			packetWriter.WriteBytes(array);
			session.SendMessage(87, packetWriter.ToArray());
			return;
		}
		IPEndPoint iPEndPoint = session.UdpAdvertisedEndpoint ?? session.UdpEndpoint;
		if (iPEndPoint != null)
		{
			SendGameplayDatagram(iPEndPoint, datagram);
		}
	}

	public void SendTick(IPEndPoint to, byte seq, byte state = 10)
	{
		byte[] buffer = new byte[8] { 21, 131, seq, 0, 0, 0, 0, state };
		try
		{
			_sock?.SendTo(buffer, to);
		}
		catch (Exception ex)
		{
			Log.Debug("udp", "tick {0}: {1}", to, ex.Message);
		}
	}

	private ClientSession? ResolveSender(IPEndPoint from)
	{
		return _world.GetSessionByUdpEndpoint(from);
	}

	private void Process(IPEndPoint from, byte[] pkt)
	{
		Log.Debug("udp", "RX {0}B de {1}", pkt.Length, from);
		HumanMatchCapture.RecordUdp(ResolveSender(from), from, pkt);
		if (RelayProbe925.TryReply(pkt, from, !IPAddress.IsLoopback(_world.Config.ListenAddress), out byte[] reply))
		{
			_sock.SendTo(reply, from);
			Log.Info("udp", "sonda de conexión v925 respondida a {0}", from);
			return;
		}
		byte[] array = _world.AcceptUdpPort2Handshake(from, pkt);
		if (array != null)
		{
			try
			{
				_sock.SendTo(array, from);
				return;
			}
			catch (Exception ex)
			{
				Log.Debug("udp", "echo {0}: {1}", from, ex.Message);
				return;
			}
		}
		if (BotTelemetryDatagram.TryUnwrap(pkt, out var gameplay, out var headlessRelay))
		{
			ProcessBotTelemetry(from, gameplay, headlessRelay);
		}
		else
		{
			if (TryNativeRelay(from, pkt) || !_relayCompatibilityEnabled)
			{
				return;
			}
			if (pkt.Length == 8 && pkt[0] == 21 && pkt[1] == 131)
			{
				ClientSession clientSession = ResolveSender(from);
				if (clientSession != null)
				{
					clientSession.LastGameplayFeedbackSeq = pkt[2];
					clientSession.LastGameplayFeedbackState = pkt[7];
					clientSession.GameplayClockFeedbackSeen = true;
					Log.Debug("udp", "[{0}] feedback 1583 seq={1:X2} state={2:X2}", clientSession.Slot, pkt[2], pkt[7]);
				}
				else
				{
					Log.Debug("udp", "feedback 1583 sin sesión ({0}) seq={1:X2} state={2:X2}", from, pkt[2], pkt[7]);
				}
			}
			if (pkt.Length < 2 || pkt[0] != 13 || pkt[1] != 3)
			{
				bool num = pkt.Length >= 2 && pkt[0] == 1 && (pkt[1] == 4 || pkt[1] == 2 || pkt[1] == 3);
				GameplayActionHeader header;
				bool flag = GameplayActionDatagram.TryParseHeader(pkt, out header);
				GameplayPeerDatagram value;
				bool flag2 = GameplayPeerDatagramCodec.TryParse(pkt, out value);
				if (num || flag || flag2)
				{
					ushort type = (flag ? header.Type : (flag2 ? value.Type : ((ushort)(pkt[0] | (pkt[1] << 8)))));
					byte? sourceSeat = (flag ? new byte?(header.SourceSlot) : (flag2 ? new byte?(value.SourceSeat) : null));
					RelayToField(from, pkt, type, sourceSeat, value);
				}
				else
				{
					Log.Debug("udp", "pacote no reconocido ({0}B de {1})", pkt.Length, from);
				}
			}
		}
	}

	private void RelayToField(IPEndPoint from, byte[] packet, ushort type, byte? sourceSeat, GameplayPeerDatagram peerDatagram)
	{
		ClientSession clientSession = ResolveSender(from);
		if (clientSession == null || !clientSession.InField)
		{
			Log.Warn("udp", "datagrama 0x{0:X4} descartado de endpoint no autenticado {1}", type, from);
			return;
		}
		bool num;
		if (peerDatagram.Type == 0)
		{
			if (!sourceSeat.HasValue)
			{
				goto IL_00f5;
			}
			num = sourceSeat == clientSession.FieldSeat;
		}
		else
		{
			num = GameplayPeerDatagramCodec.SourceMatches(peerDatagram, clientSession.FieldSeat, packet);
		}
		if (!num)
		{
			Log.Warn("udp", "datagrama 0x{0:X4} descartado: seat declarado {1} != autenticado {2}", type, sourceSeat?.ToString() ?? "-", clientSession.FieldSeat);
			return;
		}
		goto IL_00f5;
		IL_00f5:
		if (!_relayLimits.TryConsume(clientSession.Slot, clientSession.UdpKey, Environment.TickCount64))
		{
			Log.Debug("udp", "datagrama 0x{0:X4} limitado para slot {1}", type, clientSession.Slot);
		}
		else
		{
			ApplyBotInput(clientSession, type, packet);
			packet = AmyRoseEnhancer.Apply(clientSession, packet);
			RelayToUdpPeers(clientSession, packet, type);
		}
	}

	private void ProcessBotTelemetry(IPEndPoint from, ReadOnlySpan<byte> packet, bool headlessRelay)
	{
		ClientSession clientSession = ResolveSender(from);
		ushort type;
		if (clientSession == null || !clientSession.InField)
		{
			Log.Debug("udp", "telemetria de bot fora de partida descartada de {0}", from);
		}
		else if (!TryValidateBotTelemetry(packet, clientSession.FieldSeat, out type))
		{
			Log.Warn("udp", "telemetría de bot no válida del slot {0} ({1})", clientSession.Slot, from);
		}
		else if (_relayLimits.TryConsume(clientSession.Slot, clientSession.UdpKey, Environment.TickCount64))
		{
			ApplyBotInput(clientSession, type, packet);
			if (headlessRelay)
			{
				RelayToAdvertisedPeers(clientSession, packet, type);
				return;
			}
			Log.Debug("udp", "telemetria 0x{0:X4} aplicada únicamente en el servidor para slot {1}", type, clientSession.Slot);
		}
	}

	private void RelayToAdvertisedPeers(ClientSession sender, ReadOnlySpan<byte> packet, ushort type)
	{
		byte[] buffer = packet.ToArray();
		int num = 0;
		foreach (ClientSession session in _world.Sessions)
		{
			IPEndPoint udpAdvertisedEndpoint = session.UdpAdvertisedEndpoint;
			if (session.InField && udpAdvertisedEndpoint != null && session != sender && session.FieldId == sender.FieldId)
			{
				try
				{
					_sock.SendTo(buffer, udpAdvertisedEndpoint);
					num++;
				}
				catch (SocketException ex)
				{
					Log.Debug("udp", "relay headless 0x{0:X4} para {1}: {2}", type, udpAdvertisedEndpoint, ex.Message);
				}
			}
		}
		Log.Debug("udp", "telemetría headless 0x{0:X4} relay p/ {1} peer(s) del field {2}", type, num, sender.FieldId);
	}

	private void RelayToUdpPeers(ClientSession sender, ReadOnlySpan<byte> packet, ushort type)
	{
		byte[] buffer = packet.ToArray();
		int num = 0;
		foreach (ClientSession session in _world.Sessions)
		{
			if (session.InField && session.UdpEndpoint != null && session != sender && session.FieldId == sender.FieldId)
			{
				try
				{
					_sock.SendTo(buffer, session.UdpEndpoint);
					num++;
				}
				catch (SocketException ex)
				{
					Log.Debug("udp", "relay 0x{0:X4} para {1}: {2}", type, session.UdpEndpoint, ex.Message);
				}
			}
		}
		Log.Debug("udp", "datagrama 0x{0:X4} relay p/ {1} peer(s) del field {2}", type, num, sender.FieldId);
	}

	private static bool TryValidateBotTelemetry(ReadOnlySpan<byte> packet, byte senderSeat, out ushort type)
	{
		type = 0;
		if (GameplayActionDatagram.TryParseMove(packet, out var action) && action.Header.SourceSlot == senderSeat && action.SourceEcho == senderSeat)
		{
			type = action.Header.Type;
			return true;
		}
		if (GameplayActionDatagram.TryParseAnimation(packet, out var action2) && action2.Header.SourceSlot == senderSeat && action2.SourceEcho == senderSeat && action2.Kind == PlayerAnimationKind.Attack)
		{
			type = action2.Header.Type;
			return true;
		}
		return false;
	}

	private void ApplyBotInput(ClientSession sender, ushort type, ReadOnlySpan<byte> packet)
	{
		GameplayAnimationAction action;
		if (type == 778 && BotMovement.TryReadPose(packet, out var position, out var heading))
		{
			UpdateHumanPose(sender, position, heading);
		}
		else if (type == 785 && GameplayActionDatagram.TryParseAnimation(packet, out action))
		{
			_world.RegisterHumanAnimation(sender, action);
		}
	}

	private void UpdateHumanPose(ClientSession sender, BotVector position, float heading)
	{
		Field field = _world.GetField(sender.FieldId);
		if (field == null)
		{
			return;
		}
		lock (field.SyncRoot)
		{
			PlayerRec playerRec = field.FindRec(sender);
			if (playerRec != null)
			{
				playerRec.Position = position;
				playerRec.Heading = heading;
			}
		}
	}

	private bool TryNativeRelay(IPEndPoint from, byte[] pkt)
	{
		if (!_world.Config.UdpNativeRelayEnabled || pkt.Length < 15)
		{
			return false;
		}
		ClientSession clientSession = null;
		IPAddress udpPublicAddress = _world.Config.UdpPublicAddress;
		IPAddress iPAddress = ((udpPublicAddress != null && udpPublicAddress.AddressFamily == AddressFamily.InterNetwork) ? udpPublicAddress : null);
		if (iPAddress == null)
		{
			clientSession = ResolveSender(from);
			if (clientSession == null)
			{
				return false;
			}
			iPAddress = Login925Endpoints.Relay(null, clientSession.LocalAddress);
		}
		if (!NativeRelay925.TryReadHeader(pkt, RelayCipher(iPAddress), out var header))
		{
			return false;
		}
		if (clientSession == null)
		{
			clientSession = _world.GetSession(header.SourceSlot);
		}
		if (clientSession == null || clientSession.Slot != header.SourceSlot || !clientSession.Connected || !clientSession.SlotActive)
		{
			Log.Debug("udp", "relé nativo: slot {0} sin sesión ({1})", header.SourceSlot, from);
			return true;
		}
		if (header.TargetSlot == 65534)
		{
			RegisterRelayEndpoint(clientSession, from);
			return true;
		}
		if (!IsKnownEndpoint(clientSession, from))
		{
			Log.Debug("udp", "relé nativo: slot {0} desde endpoint no autenticado {1}", clientSession.Slot, from);
			return true;
		}
		if (!clientSession.InField)
		{
			return true;
		}
		if (!_nativeRelayLimits.TryConsume(clientSession.Slot, clientSession.UdpKey, Environment.TickCount64))
		{
			Log.Debug("udp", "relé nativo limitado para slot {0}", clientSession.Slot);
			return true;
		}
		if (header.TargetSlot == ushort.MaxValue)
		{
			foreach (ClientSession session2 in _world.Sessions)
			{
				if (session2 != clientSession && session2.InField && session2.FieldId == clientSession.FieldId)
				{
					ForwardNative(clientSession, session2, pkt);
				}
			}
			return true;
		}
		ClientSession session = _world.GetSession(header.TargetSlot);
		if (session == null || session == clientSession || !session.InField || session.FieldId != clientSession.FieldId)
		{
			Log.Debug("udp", "relé nativo: destino {0} fuera de la sala de slot {1}", header.TargetSlot, clientSession.Slot);
			return true;
		}
		ForwardNative(clientSession, session, pkt);
		return true;
	}

	private Blowfish925 RelayCipher(IPAddress relay)
	{
		return _relayCiphers.GetOrAdd(relay, (IPAddress address) => new Blowfish925(NativeRelay925.Key(address, (ushort)_world.Config.UdpPort2)));
	}

	private void RegisterRelayEndpoint(ClientSession sender, IPEndPoint from)
	{
		if (!IPAddress.TryParse(sender.RemoteIp, out IPAddress address) || !UdpPeerAddress925.SameHost(address, from.Address))
		{
			Log.Warn("udp", "relé nativo: registro del slot {0} rechazado, IP {1} distinta del TCP {2}", sender.Slot, from.Address, sender.RemoteIp);
			return;
		}
		(uint, IPEndPoint) tuple = (sender.UdpKey, from);
		if (_relayEndpoints.TryGetValue(sender.Slot, out (uint, IPEndPoint) value))
		{
			var (num, iPEndPoint) = value;
			var (num2, iPEndPoint2) = tuple;
			if (num == num2 && iPEndPoint == iPEndPoint2)
			{
				return;
			}
		}
		_relayEndpoints[sender.Slot] = tuple;
		Log.Info("udp", "[{0}] relé nativo registrado en {1}", sender.Slot, from);
	}

	private IPEndPoint? RelayEndpointOf(ClientSession session)
	{
		if (!_relayEndpoints.TryGetValue(session.Slot, out (uint, IPEndPoint) value) || value.Item1 != session.UdpKey)
		{
			return null;
		}
		return value.Item2;
	}

	private bool IsKnownEndpoint(ClientSession session, IPEndPoint from)
	{
		if (!from.Equals(session.UdpEndpoint1) && !from.Equals(session.UdpEndpoint2))
		{
			return from.Equals(RelayEndpointOf(session));
		}
		return true;
	}

	private void ForwardNative(ClientSession sender, ClientSession target, byte[] datagram)
	{
		IPEndPoint iPEndPoint = RelayEndpointOf(target) ?? target.UdpEndpoint;
		if (iPEndPoint != null)
		{
			try
			{
				_sock.SendTo(datagram, iPEndPoint);
			}
			catch (SocketException ex)
			{
				Log.Debug("udp", "relé nativo a {0}: {1}", iPEndPoint, ex.Message);
				return;
			}
			if (_relayPairsLogged.Count > 4096)
			{
				_relayPairsLogged.Clear();
			}
			if (_relayPairsLogged.TryAdd((sender.Slot, target.Slot), 0))
			{
				Log.Info("udp", "relé nativo en uso: slot {0} -> slot {1} ({2})", sender.Slot, target.Slot, iPEndPoint);
			}
		}
	}
}
