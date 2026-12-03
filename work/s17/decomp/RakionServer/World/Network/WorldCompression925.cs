using System;
using System.Collections.Generic;
using System.IO;

namespace RakionServer.World.Network;

public static class WorldCompression925
{
	private sealed record Node(int Weight, int Symbol, Node? Left = null, Node? Right = null);

	public static byte[] EncodeMessage(byte[] message)
	{
		if (message.Length < 2 || message.Length > 8193)
		{
			throw new ArgumentOutOfRangeException("message");
		}
		byte[] array = new byte[message.Length - 2];
		Array.Copy(message, 2, array, 0, array.Length);
		byte[] array2 = EncodePayload(array);
		byte[] array3 = new byte[array2.Length + 2];
		Array.Copy(message, array3, 2);
		Array.Copy(array2, 0, array3, 2, array2.Length);
		return array3;
	}

	public static byte[] EncodePayload(byte[] data)
	{
		if (data.Length > 8191)
		{
			throw new ArgumentOutOfRangeException("data");
		}
		int[] array = new int[256];
		byte[] array2 = data;
		foreach (byte b in array2)
		{
			array[b]++;
		}
		List<Node> list = new List<Node>();
		int num = 0;
		for (int j = 0; j < array.Length; j++)
		{
			if (array[j] > 0)
			{
				Push(list, new Node(array[j], j));
				num++;
			}
		}
		while (list.Count > 1)
		{
			Node node = Pop(list);
			Node node2 = Pop(list);
			Push(list, new Node(node.Weight + node2.Weight, -1, node, node2));
		}
		byte[][] array3 = new byte[256][];
		if (list.Count > 0)
		{
			AssignCodes(list[0], new List<byte>(), array3);
		}
		int num2 = 0;
		array2 = data;
		foreach (byte b2 in array2)
		{
			num2 += array3[b2].Length;
		}
		int num3 = ((num == 1) ? data.Length : num2);
		if (num3 > 65535)
		{
			throw new InvalidDataException("Mensaje v925 demasiado grande.");
		}
		using MemoryStream memoryStream = new MemoryStream();
		using BinaryWriter binaryWriter = new BinaryWriter(memoryStream);
		binaryWriter.Write((ushort)data.Length);
		binaryWriter.Write((ushort)(num * 3));
		binaryWriter.Write((ushort)num3);
		for (int k = 0; k < array.Length; k++)
		{
			if (array[k] > 0)
			{
				binaryWriter.Write((byte)k);
				binaryWriter.Write((ushort)array[k]);
			}
		}
		byte[] array4 = new byte[(num2 + 7) / 8 + 1];
		int num4 = 0;
		array2 = data;
		foreach (byte b3 in array2)
		{
			byte[] array5 = array3[b3];
			foreach (byte b4 in array5)
			{
				array4[num4 / 8] |= (byte)(b4 << num4 % 8);
				num4++;
			}
		}
		binaryWriter.Write(array4);
		return memoryStream.ToArray();
	}

	private static void AssignCodes(Node node, List<byte> path, byte[][] codes)
	{
		if (node.Symbol >= 0)
		{
			codes[node.Symbol] = path.ToArray();
			return;
		}
		path.Add(0);
		AssignCodes(node.Left, path, codes);
		path[path.Count - 1] = 1;
		AssignCodes(node.Right, path, codes);
		path.RemoveAt(path.Count - 1);
	}

	private static void Push(List<Node> heap, Node value)
	{
		int count = heap.Count;
		heap.Add(value);
		BubbleUp(heap, count, value);
	}

	private static void BubbleUp(List<Node> heap, int hole, Node value)
	{
		while (hole > 0)
		{
			int num = (hole - 1) / 2;
			if (heap[num].Weight <= value.Weight)
			{
				break;
			}
			heap[hole] = heap[num];
			hole = num;
		}
		heap[hole] = value;
	}

	private static Node Pop(List<Node> heap)
	{
		Node result = heap[0];
		Node value = heap[heap.Count - 1];
		heap.RemoveAt(heap.Count - 1);
		int count = heap.Count;
		if (count == 0)
		{
			return result;
		}
		int num = 0;
		int num2;
		for (num2 = 2; num2 < count; num2 = 2 * num2 + 2)
		{
			if (heap[num2].Weight > heap[num2 - 1].Weight)
			{
				num2--;
			}
			heap[num] = heap[num2];
			num = num2;
		}
		if (num2 == count)
		{
			heap[num] = heap[num2 - 1];
			num = num2 - 1;
		}
		BubbleUp(heap, num, value);
		return result;
	}
}
