using System;
using System.Buffers.Binary;

namespace RakionServer.World.Network;

public static class GameplayActionDatagram
{
	public const ushort MoveType = 778;

	public const ushort SyncType = 783;

	public const ushort AnimationType = 785;

	public const int MoveSize = 26;

	public const int SyncSize = 14;

	public const int AnimationSize = 10;

	public const int ExtendedAnimationSize = 12;

	private const ushort ReliableTransportBit = 32768;

	public static bool TryParseHeader(ReadOnlySpan<byte> packet, out GameplayActionHeader header)
	{
		header = default(GameplayActionHeader);
		if (packet.Length < 7)
		{
			return false;
		}
		ushort type = BinaryPrimitives.ReadUInt16LittleEndian(packet);
		if (!HasValidSize(type, packet.Length))
		{
			return false;
		}
		header = new GameplayActionHeader(type, BinaryPrimitives.ReadUInt32LittleEndian(packet.Slice(2, packet.Length - 2)), packet[6]);
		return true;
	}

	public static bool TryParseMove(ReadOnlySpan<byte> packet, out GameplayMoveAction action)
	{
		action = default(GameplayMoveAction);
		if (!TryParseHeader(packet, out var header) || header.Type != 778)
		{
			return false;
		}
		byte b = packet[9];
		action = new GameplayMoveAction
		{
			Header = header,
			DeltaMilliseconds = ReadU16(packet, 7),
			SourceEcho = (byte)(b & 0x1Fu),
			State = (PlayerActionState)((uint)(b >> 5) & 3u),
			ActionCode = packet[10],
			PositionX = ReadI16(packet, 11),
			PositionY = ReadI16(packet, 13),
			PositionZ = ReadI16(packet, 15),
			AngleWord = ReadI16(packet, 17),
			AngleByte = packet[19],
			ViewRotationX = ReadI16(packet, 20),
			ViewRotationY = ReadI16(packet, 22),
			ViewRotationZ = ReadI16(packet, 24)
		};
		return true;
	}

	public static bool TryParseSync(ReadOnlySpan<byte> packet, out GameplaySyncAction action)
	{
		action = default(GameplaySyncAction);
		if (!TryParseHeader(packet, out var header) || header.Type != 783)
		{
			return false;
		}
		action = new GameplaySyncAction
		{
			Header = header,
			SourceEcho = packet[7],
			LifeState = packet[8],
			PlayerValueA = packet[9],
			AnimatorValue = packet[10],
			PlayerValueB = packet[11],
			ControlMode = packet[12],
			ControlDetail = packet[13]
		};
		return true;
	}

	public static bool TryParseAnimation(ReadOnlySpan<byte> packet, out GameplayAnimationAction action)
	{
		action = default(GameplayAnimationAction);
		if (!TryParseHeader(packet, out var header) || header.Type != 785)
		{
			return false;
		}
		PlayerAnimationKind playerAnimationKind = (PlayerAnimationKind)packet[8];
		if ((int)playerAnimationKind > 2)
		{
			return false;
		}
		bool flag = packet.Length == 12;
		if (playerAnimationKind == PlayerAnimationKind.Damage && !flag)
		{
			return false;
		}
		action = new GameplayAnimationAction
		{
			Header = header,
			SourceEcho = packet[7],
			Kind = playerAnimationKind,
			Argument0 = packet[9],
			Argument1 = (byte)(flag ? packet[10] : 0),
			Argument2 = (byte)(flag ? packet[11] : 0),
			HasExtendedPayload = flag
		};
		return true;
	}

	public static byte[] BuildTunnelPayload(ReadOnlySpan<byte> datagram)
	{
		if (!TryParseHeader(datagram, out var _) && !GameplayPeerDatagramCodec.TryParse(datagram, out var _))
		{
			throw new ArgumentException("Datagrama de gameplay no válido.", "datagram");
		}
		byte[] array = new byte[datagram.Length - 5];
		datagram.Slice(0, 2).CopyTo(array);
		datagram.Slice(7, datagram.Length - 7).CopyTo(array.AsSpan(2));
		ushort num = BinaryPrimitives.ReadUInt16LittleEndian(array);
		if ((num & 0x8000u) != 0)
		{
			BinaryPrimitives.WriteUInt16LittleEndian(array, (ushort)(num & 0xFFFF7FFFu));
		}
		return array;
	}

	private static bool HasValidSize(ushort type, int size)
	{
		return type switch
		{
			778 => size == 26, 
			783 => size == 14, 
			785 => (size == 10 || size == 12) ? true : false, 
			_ => false, 
		};
	}

	private static ushort ReadU16(ReadOnlySpan<byte> packet, int offset)
	{
		return BinaryPrimitives.ReadUInt16LittleEndian(packet.Slice(offset, packet.Length - offset));
	}

	private static short ReadI16(ReadOnlySpan<byte> packet, int offset)
	{
		return BinaryPrimitives.ReadInt16LittleEndian(packet.Slice(offset, packet.Length - offset));
	}
}
