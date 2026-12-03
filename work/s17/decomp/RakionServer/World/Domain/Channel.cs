using System;
using System.Collections.Generic;

namespace RakionServer.World.Domain;

public sealed class Channel
{
	public const byte NoOwnerSlot = 100;

	private const int WireSlotCount = 100;

	private readonly ushort?[] _members = new ushort?[100];

	private readonly bool _managedOwner;

	private byte _ownerSlot = 100;

	public int Id { get; }

	public string Name { get; }

	public string Password { get; }

	public byte Type { get; }

	public byte Capacity { get; }

	public bool Special { get; }

	public byte OwnerSlot
	{
		get
		{
			lock (_members)
			{
				return _ownerSlot;
			}
		}
	}

	public Channel(int id, ChannelOptions? options = null)
	{
		if ((object)options == null)
		{
			options = new ChannelOptions();
		}
		Id = id;
		Name = ((options.Name.Length > 0) ? options.Name : $"Channel{id}");
		Password = options.Password;
		Type = options.Type;
		Capacity = (byte)Math.Clamp((int)options.Capacity, 1, 100);
		Special = options.Special;
		_managedOwner = options.ManagedOwner;
	}

	public bool TryJoin(ushort sessionSlot, out byte channelSlot)
	{
		lock (_members)
		{
			for (byte b = 0; b < 100; b++)
			{
				if (_members[b] == sessionSlot)
				{
					channelSlot = b;
					return true;
				}
			}
			for (byte b2 = 0; b2 < Capacity; b2++)
			{
				if (!_members[b2].HasValue)
				{
					_members[b2] = sessionSlot;
					if (_managedOwner && _ownerSlot == 100)
					{
						_ownerSlot = b2;
					}
					channelSlot = b2;
					return true;
				}
			}
		}
		channelSlot = byte.MaxValue;
		return false;
	}

	public bool TryLeave(ushort sessionSlot, out ChannelLeaveResult result)
	{
		lock (_members)
		{
			for (byte b = 0; b < 100; b++)
			{
				if (_members[b] == sessionSlot)
				{
					_members[b] = null;
					byte? newOwnerSlot = ((_managedOwner && b == _ownerSlot) ? TransferOwner() : null);
					result = new ChannelLeaveResult(b, newOwnerSlot);
					return true;
				}
			}
		}
		result = default(ChannelLeaveResult);
		return false;
	}

	private byte? TransferOwner()
	{
		for (byte b = 0; b < 100; b++)
		{
			if (_members[b].HasValue)
			{
				_ownerSlot = b;
				return b;
			}
		}
		_ownerSlot = 100;
		return null;
	}

	public ChannelMemberSlot[] Snapshot()
	{
		List<ChannelMemberSlot> list = new List<ChannelMemberSlot>();
		lock (_members)
		{
			for (byte b = 0; b < 100; b++)
			{
				if (_members[b].HasValue)
				{
					list.Add(new ChannelMemberSlot(b, _members[b].Value));
				}
			}
		}
		return list.ToArray();
	}
}
