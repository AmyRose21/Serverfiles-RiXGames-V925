using System.Collections.Generic;
using RakionServer.World.Network;

namespace RakionServer.World.Domain;

public sealed class Room
{
	public int Id;

	public readonly List<ClientSession> Members;

	public Room(int id)
	{
		Id = id;
		Members = new List<ClientSession>();
		base._002Ector();
	}

	public void Add(ClientSession s)
	{
		lock (Members)
		{
			if (!Members.Contains(s))
			{
				Members.Add(s);
			}
		}
	}

	public void Remove(ClientSession s)
	{
		lock (Members)
		{
			Members.Remove(s);
		}
	}

	public void Broadcast(byte[] payload, ClientSession? except = null)
	{
		ClientSession[] array;
		lock (Members)
		{
			array = Members.ToArray();
		}
		ClientSession[] array2 = array;
		foreach (ClientSession clientSession in array2)
		{
			if (clientSession != except)
			{
				clientSession.SendLobby(payload);
			}
		}
	}
}
