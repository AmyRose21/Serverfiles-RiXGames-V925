using System;

namespace RakionServer.World.Network;

public sealed class UdpRelayRateLimiter
{
	private readonly int _tokensPerSecond;

	private readonly int _burst;

	private double _tokens;

	private long _lastMs;

	public UdpRelayRateLimiter(int tokensPerSecond, int burst, long nowMs)
	{
		_tokensPerSecond = Math.Max(1, tokensPerSecond);
		_burst = Math.Max(_tokensPerSecond, burst);
		_tokens = _burst;
		_lastMs = nowMs;
	}

	public bool TryConsume(long nowMs)
	{
		lock (this)
		{
			long num = Math.Max(0L, nowMs - _lastMs);
			_tokens = Math.Min(_burst, _tokens + (double)(num * _tokensPerSecond) / 1000.0);
			_lastMs = Math.Max(_lastMs, nowMs);
			if (_tokens < 1.0)
			{
				return false;
			}
			_tokens -= 1.0;
			return true;
		}
	}
}
