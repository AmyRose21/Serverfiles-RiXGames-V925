using System;
using System.Collections.Generic;

namespace RakionServer.World.Network;

public static class InventoryArrangeFrames
{
	private const int RecordSize = 56;

	public static byte[] Result(byte bag, IReadOnlyList<Shop925Writer.StorageRecord?> cells)
	{
		if (cells.Count != 30)
		{
			throw new ArgumentException("Hacen falta 30 casillas.", "cells");
		}
		byte[] array = new byte[4 + cells.Count * 56];
		array[0] = 178;
		array[2] = bag;
		array[3] = (byte)cells.Count;
		for (int i = 0; i < cells.Count; i++)
		{
			Shop925Writer.WriteStorageRecord(array.AsSpan(4 + i * 56, 56), cells[i] ?? new Shop925Writer.StorageRecord(0, 0, 0, 0u, 0u, 0u, Posted: false, 0));
		}
		return array;
	}
}
