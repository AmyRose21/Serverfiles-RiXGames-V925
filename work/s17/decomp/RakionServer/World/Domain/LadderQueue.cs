using System;
using System.Collections.Generic;
using System.Linq;

namespace RakionServer.World.Domain;

public sealed class LadderQueue<T> where T : class
{
	private sealed record Entry(T Player, int TeamSize, uint Rating, long Order, byte[]? Maps);

	private readonly object _sync = new object();

	private readonly List<Entry> _entries = new List<Entry>();

	private long _order;

	public int Count
	{
		get
		{
			lock (_sync)
			{
				return _entries.Count;
			}
		}
	}

	public bool Contains(T player)
	{
		T player2 = player;
		lock (_sync)
		{
			return _entries.Any((Entry entry) => entry.Player == player2);
		}
	}

	public bool Enqueue(T player, int teamSize, uint rating, IReadOnlyCollection<byte>? maps = null)
	{
		T player2 = player;
		if (teamSize < 1)
		{
			throw new ArgumentOutOfRangeException("teamSize");
		}
		byte[] maps2 = ((maps != null && maps.Count > 0) ? maps.Distinct().ToArray() : null);
		lock (_sync)
		{
			if (_entries.Any((Entry entry) => entry.Player == player2))
			{
				return false;
			}
			_entries.Add(new Entry(player2, teamSize, rating, ++_order, maps2));
			return true;
		}
	}

	public bool Remove(T player)
	{
		T player2 = player;
		lock (_sync)
		{
			return _entries.RemoveAll((Entry entry) => entry.Player == player2) > 0;
		}
	}

	public LadderTeams<T>? TryMatch(int teamSize, Func<T, bool>? eligible = null)
	{
		Func<T, bool> eligible2 = eligible;
		lock (_sync)
		{
			if (eligible2 != null)
			{
				_entries.RemoveAll((Entry entry) => entry.TeamSize == teamSize && !eligible2(entry.Player));
			}
			Entry[] array = (from entry in _entries
				where entry.TeamSize == teamSize
				orderby entry.Order
				select entry).ToArray();
			if (array.Length < teamSize * 2)
			{
				return null;
			}
			List<(byte?, Entry[])> list = new List<(byte?, Entry[])>();
			foreach (byte? map2 in array.Where((Entry entry) => entry.Maps != null).SelectMany((Entry entry) => entry.Maps).Distinct()
				.Select((Func<byte, byte?>)((byte map) => map))
				.Append(null))
			{
				Entry[] array2 = array.Where((Entry entry) => map2.HasValue ? (entry.Maps == null || entry.Maps.Contains(map2.Value)) : (entry.Maps == null)).Take(teamSize * 2).ToArray();
				if (array2.Length == teamSize * 2)
				{
					list.Add((map2, array2));
				}
			}
			if (list.Count == 0)
			{
				return null;
			}
			(byte?, Entry[])[] array3 = list.OrderBy<(byte?, Entry[]), long>(((byte? Map, Entry[] Group) candidate) => candidate.Group[^1].Order).ThenBy<(byte?, Entry[]), string>(((byte? Map, Entry[] Group) candidate) => string.Join(",", candidate.Group.Select((Entry entry) => entry.Order.ToString("D19"))), StringComparer.Ordinal).ToArray();
			Entry[] first = array3[0].Item2;
			(byte?, Entry[])[] array4 = array3.Where(((byte? Map, Entry[] Group) candidate) => candidate.Group.SequenceEqual(first)).ToArray();
			(byte?, Entry[]) tuple = array4[(array4.Length != 1) ? Random.Shared.Next(array4.Length) : 0];
			byte? item = tuple.Item1;
			Entry[] item2 = tuple.Item2;
			Entry[] array5 = item2;
			foreach (Entry item3 in array5)
			{
				_entries.Remove(item3);
			}
			List<T> list2 = new List<T>(teamSize);
			List<T> list3 = new List<T>(teamSize);
			Entry[] array6 = (from entry in item2
				orderby entry.Rating descending, entry.Order
				select entry).ToArray();
			for (int j = 0; j < array6.Length; j++)
			{
				(((j + 1) / 2 % 2 == 0) ? list2 : list3).Add(array6[j].Player);
			}
			return new LadderTeams<T>(list2, list3, item);
		}
	}
}
