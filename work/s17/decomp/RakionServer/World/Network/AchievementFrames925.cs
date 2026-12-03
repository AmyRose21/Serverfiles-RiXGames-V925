using System;
using System.Buffers.Binary;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Runtime.CompilerServices;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class AchievementFrames925
{
	[CompilerGenerated]
	private sealed class _003CLists_003Ed__14 : IEnumerable<byte[]>, IEnumerable, IEnumerator<byte[]>, IEnumerator, IDisposable
	{
		private int _003C_003E1__state;

		private byte[] _003C_003E2__current;

		private int _003C_003El__initialThreadId;

		private ushort opcode;

		public ushort _003C_003E3__opcode;

		private IReadOnlyList<AchievementProgressEntry> entries;

		public IReadOnlyList<AchievementProgressEntry> _003C_003E3__entries;

		private int _003Cstart_003E5__2;

		byte[] IEnumerator<byte[]>.Current
		{
			[DebuggerHidden]
			get
			{
				return _003C_003E2__current;
			}
		}

		object IEnumerator.Current
		{
			[DebuggerHidden]
			get
			{
				return _003C_003E2__current;
			}
		}

		[DebuggerHidden]
		public _003CLists_003Ed__14(int _003C_003E1__state)
		{
			this._003C_003E1__state = _003C_003E1__state;
			_003C_003El__initialThreadId = Environment.CurrentManagedThreadId;
		}

		[DebuggerHidden]
		void IDisposable.Dispose()
		{
			_003C_003E1__state = -2;
		}

		private bool MoveNext()
		{
			switch (_003C_003E1__state)
			{
			default:
				return false;
			case 0:
				_003C_003E1__state = -1;
				if (opcode != 309 && opcode != 308)
				{
					throw new ArgumentOutOfRangeException("opcode");
				}
				_003Cstart_003E5__2 = 0;
				break;
			case 1:
				_003C_003E1__state = -1;
				_003Cstart_003E5__2 += 30;
				break;
			}
			if (_003Cstart_003E5__2 < entries.Count)
			{
				int num = Math.Min(30, entries.Count - _003Cstart_003E5__2);
				byte[] array = new byte[213];
				BinaryPrimitives.WriteUInt16LittleEndian(array, opcode);
				array[2] = (byte)num;
				for (int i = 0; i < num; i++)
				{
					AchievementProgressEntry achievementProgressEntry = entries[_003Cstart_003E5__2 + i];
					Span<byte> destination = array.AsSpan(3 + i * 7, 7);
					BinaryPrimitives.WriteUInt16LittleEndian(destination, achievementProgressEntry.Id);
					BinaryPrimitives.WriteUInt32LittleEndian(destination.Slice(2, destination.Length - 2), achievementProgressEntry.Progress);
					destination[6] = (achievementProgressEntry.Completed ? ((byte)1) : ((byte)0));
				}
				_003C_003E2__current = array;
				_003C_003E1__state = 1;
				return true;
			}
			return false;
		}

		bool IEnumerator.MoveNext()
		{
			//ILSpy generated this explicit interface implementation from .override directive in MoveNext
			return this.MoveNext();
		}

		[DebuggerHidden]
		void IEnumerator.Reset()
		{
			throw new NotSupportedException();
		}

		[DebuggerHidden]
		IEnumerator<byte[]> IEnumerable<byte[]>.GetEnumerator()
		{
			_003CLists_003Ed__14 _003CLists_003Ed__;
			if (_003C_003E1__state == -2 && _003C_003El__initialThreadId == Environment.CurrentManagedThreadId)
			{
				_003C_003E1__state = 0;
				_003CLists_003Ed__ = this;
			}
			else
			{
				_003CLists_003Ed__ = new _003CLists_003Ed__14(0);
			}
			_003CLists_003Ed__.opcode = _003C_003E3__opcode;
			_003CLists_003Ed__.entries = _003C_003E3__entries;
			return _003CLists_003Ed__;
		}

		[DebuggerHidden]
		IEnumerator IEnumerable.GetEnumerator()
		{
			return ((IEnumerable<byte[]>)this).GetEnumerator();
		}
	}

	public const ushort RequestOpcode = 307;

	public const ushort StatusOpcode = 307;

	public const ushort SubListOpcode = 308;

	public const ushort MainListOpcode = 309;

	public const ushort RecentOpcode = 310;

	public const ushort TitleRequestOpcode = 311;

	public const ushort TitleResultOpcode = 311;

	public const ushort TitleOpcode = 312;

	public const ushort PointsOpcode = 313;

	public const int ListCapacity = 30;

	public const int RecordLength = 7;

	public const int ListBodyLength = 211;

	public const byte Ok = 0;

	public const byte Failed = 1;

	[IteratorStateMachine(typeof(_003CLists_003Ed__14))]
	public static IEnumerable<byte[]> Lists(ushort opcode, IReadOnlyList<AchievementProgressEntry> entries)
	{
		//yield-return decompiler failed: Unexpected instruction in Iterator.Dispose()
		return new _003CLists_003Ed__14(-2)
		{
			_003C_003E3__opcode = opcode,
			_003C_003E3__entries = entries
		};
	}

	public static byte[] Recent(IReadOnlyList<ushort> ids)
	{
		byte[] array = new byte[12];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 310);
		for (int i = 0; i < 5 && i < ids.Count; i++)
		{
			BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(2 + i * 2), ids[i]);
		}
		return array;
	}

	public static byte[] Title(ushort title)
	{
		byte[] array = new byte[4];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 312);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(2), title);
		return array;
	}

	public static byte[] Points(uint points)
	{
		byte[] array = new byte[6];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 313);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), points);
		return array;
	}

	public static byte[] Status(ushort opcode, byte status)
	{
		return new byte[4]
		{
			(byte)opcode,
			(byte)(opcode >> 8),
			status,
			0
		};
	}

	public static bool TryParseTitle(ReadOnlySpan<byte> payload, out ushort title)
	{
		title = 0;
		if (payload.Length < 2)
		{
			return false;
		}
		title = BinaryPrimitives.ReadUInt16LittleEndian(payload);
		return true;
	}
}
