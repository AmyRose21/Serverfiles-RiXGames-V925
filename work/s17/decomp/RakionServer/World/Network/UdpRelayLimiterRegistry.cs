using System.Collections.Concurrent;

namespace RakionServer.World.Network;

public sealed class UdpRelayLimiterRegistry
{
	private sealed record Entry(uint SessionKey, UdpRelayRateLimiter Limiter);

	private readonly int _tokensPerSecond;

	private readonly int _burst;

	private readonly ConcurrentDictionary<ushort, Entry> _entries = new ConcurrentDictionary<ushort, Entry>();

	public UdpRelayLimiterRegistry(int tokensPerSecond, int burst)
	{
		_tokensPerSecond = tokensPerSecond;
		_burst = burst;
	}

	public bool TryConsume(ushort slot, uint sessionKey, long nowMs)
	{
		return _entries.AddOrUpdate(slot, (ushort _) => NewEntry(sessionKey, nowMs), (ushort _, Entry current) => (current.SessionKey != sessionKey) ? NewEntry(sessionKey, nowMs) : current).Limiter.TryConsume(nowMs);
	}

	private Entry NewEntry(uint sessionKey, long nowMs)
	{
		return new Entry(sessionKey, new UdpRelayRateLimiter(_tokensPerSecond, _burst, nowMs));
	}
}
