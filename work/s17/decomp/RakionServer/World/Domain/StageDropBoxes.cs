using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed class StageDropBoxes
{
	public const int MaxPending = 64;

	private readonly HashSet<uint> _pending = new HashSet<uint>();

	public bool Add(uint id)
	{
		lock (_pending)
		{
			return _pending.Count < 64 && _pending.Add(id);
		}
	}

	public bool Take(uint id)
	{
		lock (_pending)
		{
			return _pending.Remove(id);
		}
	}

	public void Clear()
	{
		lock (_pending)
		{
			_pending.Clear();
		}
	}
}
