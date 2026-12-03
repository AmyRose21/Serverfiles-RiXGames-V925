namespace RakionServer.World.Domain;

public sealed class InventoryUiState
{
	private readonly object _sync = new object();

	private bool _open;

	public bool IsOpen
	{
		get
		{
			lock (_sync)
			{
				return _open;
			}
		}
	}

	public byte Open(bool mutationInProgress)
	{
		lock (_sync)
		{
			if (mutationInProgress)
			{
				return 2;
			}
			if (_open)
			{
				return 1;
			}
			_open = true;
			return 0;
		}
	}

	public byte Close(bool mutationInProgress)
	{
		lock (_sync)
		{
			if (mutationInProgress)
			{
				return 2;
			}
			if (!_open)
			{
				return 1;
			}
			_open = false;
			return 0;
		}
	}

	public byte MutationStatus(bool mutationInProgress)
	{
		lock (_sync)
		{
			if (!_open)
			{
				return 1;
			}
			return (byte)(mutationInProgress ? 2 : 0);
		}
	}
}
