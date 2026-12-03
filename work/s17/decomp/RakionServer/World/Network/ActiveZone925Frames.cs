using System;
using System.Collections.Generic;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class ActiveZone925Frames
{
	public readonly record struct Record(ushort ItemId, byte Slot, byte Level, uint Count, uint Expiry = 0u, uint PeriodStart = 0u, bool Posted = false, ushort Appearance = 0, ushort[]? Sockets = null, ItemGrade? Grade = null, uint Serial = 0u, uint DyeColor = 0u)
	{
		public Shop925Writer.StorageRecord ToStorage(byte slot)
		{
			return new Shop925Writer.StorageRecord(ItemId, slot, Level, Count, Expiry, PeriodStart, Posted, Appearance, Sockets, Grade, Serial, DyeColor);
		}
	}

	public const byte ActiveCellCount = 23;

	public const byte BoxCellCount = 120;

	public const byte ParkCellFirst = 120;

	public const byte ParkCellEmpty = 149;

	public const byte PotionCellFirst = 17;

	public const byte ParkCellLast = 148;

	public static List<byte> AllCells()
	{
		List<byte> list = new List<byte>(23);
		for (byte b = 0; b < 23; b++)
		{
			list.Add(b);
		}
		return list;
	}

	public static List<byte> ParseCells(string? spec)
	{
		if (string.IsNullOrWhiteSpace(spec))
		{
			return AllCells();
		}
		SortedSet<byte> sortedSet = new SortedSet<byte>();
		string[] array = spec.Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
		foreach (string text in array)
		{
			int num = text.IndexOf('-');
			if (num < 0)
			{
				if (!TryParseCell(text, out var cell))
				{
					return AllCells();
				}
				sortedSet.Add(cell);
				continue;
			}
			if (TryParseCell(text.Substring(0, num), out var cell2))
			{
				string text2 = text;
				int num2 = num + 1;
				if (TryParseCell(text2.Substring(num2, text2.Length - num2), out var cell3) && cell2 <= cell3)
				{
					for (byte b = cell2; b <= cell3; b++)
					{
						sortedSet.Add(b);
					}
					continue;
				}
			}
			return AllCells();
		}
		if (sortedSet.Count != 0)
		{
			return new List<byte>(sortedSet);
		}
		return AllCells();
	}

	private static bool TryParseCell(string token, out byte cell)
	{
		cell = 0;
		if (byte.TryParse(token, out cell))
		{
			return cell < 23;
		}
		return false;
	}

	public static List<byte[]> Build(IReadOnlyList<Record> boxItems, IReadOnlyList<Record> activeItems, IReadOnlyList<byte>? cells = null, bool mirrorMoveOrder = false, bool restoreBoxSnapshot = true)
	{
		ArgumentNullException.ThrowIfNull(boxItems, "boxItems");
		ArgumentNullException.ThrowIfNull(activeItems, "activeItems");
		List<Shop925Writer.StorageRecord> list = new List<Shop925Writer.StorageRecord>(boxItems.Count);
		foreach (Record boxItem in boxItems)
		{
			if (boxItem.Slot >= 120)
			{
				throw new ArgumentException("Casilla de box fuera de rango.", "boxItems");
			}
			list.Add(boxItem.ToStorage(boxItem.Slot));
		}
		Record?[] array = new Record?[23];
		foreach (Record activeItem in activeItems)
		{
			if (activeItem.Slot >= 23)
			{
				throw new ArgumentException("Celda activa fuera de rango.", "activeItems");
			}
			if (array[activeItem.Slot].HasValue)
			{
				throw new ArgumentException("Celda activa duplicada.", "activeItems");
			}
			array[activeItem.Slot] = activeItem;
		}
		List<byte> obj = ((cells == null) ? AllCells() : NormalizeCells(cells));
		List<Shop925Writer.StorageRecord> list2 = new List<Shop925Writer.StorageRecord>(list.Count + activeItems.Count);
		list2.AddRange(list);
		List<byte[]> list3 = new List<byte[]>(obj.Count);
		byte b = 120;
		foreach (byte item in obj)
		{
			Record? record = array[item];
			if (!record.HasValue && item >= 17)
			{
				continue;
			}
			byte slot = 149;
			byte b2 = 0;
			if (record.HasValue)
			{
				if (b > 148)
				{
					throw new InvalidOperationException("Sin casillas de parqueo para la zona activa.");
				}
				slot = b++;
				b2 = record.Value.Level;
				list2.Add(record.Value.ToStorage(slot));
			}
			if (mirrorMoveOrder)
			{
				list3.Add(Shop925Writer.MoveResult(0, 1, Shop925Writer.WireSlot(1, item), b2, 0, Shop925Writer.WireSlot(0, slot), b2));
			}
			else
			{
				list3.Add(Shop925Writer.MoveResult(0, 0, Shop925Writer.WireSlot(0, slot), b2, 1, Shop925Writer.WireSlot(1, item), b2));
			}
		}
		List<byte[]> list4 = new List<byte[]>(list3.Count + ((!restoreBoxSnapshot) ? 1 : 2)) { Shop925Writer.StorageSnapshot(list2) };
		list4.AddRange(list3);
		if (restoreBoxSnapshot)
		{
			list4.Add(Shop925Writer.StorageSnapshot(list));
		}
		return list4;
	}

	private static List<byte> NormalizeCells(IReadOnlyList<byte> cells)
	{
		SortedSet<byte> sortedSet = new SortedSet<byte>();
		foreach (byte cell in cells)
		{
			if (cell >= 23)
			{
				throw new ArgumentException("Celda activa fuera de rango.", "cells");
			}
			if (!sortedSet.Add(cell))
			{
				throw new ArgumentException("Celda activa duplicada.", "cells");
			}
		}
		if (sortedSet.Count == 0)
		{
			throw new ArgumentException("Sin celdas activas que repintar.", "cells");
		}
		return new List<byte>(sortedSet);
	}
}
