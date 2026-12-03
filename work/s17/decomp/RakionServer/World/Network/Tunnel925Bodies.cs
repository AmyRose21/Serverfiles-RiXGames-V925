using System;
using System.Buffers.Binary;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class Tunnel925Bodies
{
	public const ushort MoveType = 778;

	public const ushort EventType = 780;

	public const ushort AnimationType = 785;

	public const ushort LoadedType = 1283;

	public const ushort FirstMoveDelta = ushort.MaxValue;

	public const int MoveSize = 21;

	private const byte GroundedState = 1;

	private const byte PlayerClass = 1;

	private const ushort PlayerObjectType = 410;

	private const ushort VitalsSub = 13;

	private const ushort DeathSub = 17;

	private const ushort SpawnProtectionSub = 54;

	private const int EventHeaderSize = 14;

	private const short ForwardInput = -599;

	private const short BackwardInput = 300;

	private const short LeftInput = -359;

	private const short RightInput = 360;

	private const byte NormalHitType = 2;

	public static byte[] Move(byte seat, ushort deltaMs, BotVector position, float heading, BotControls controls)
	{
		byte[] array = new byte[21];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 778);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(2), deltaMs);
		array[4] = (byte)(seat | 0x20u);
		BinaryPrimitives.WriteInt16LittleEndian(array.AsSpan(6), BotMovement.ToWire(position.X));
		BinaryPrimitives.WriteInt16LittleEndian(array.AsSpan(8), BotMovement.ToWire(position.Y));
		BinaryPrimitives.WriteInt16LittleEndian(array.AsSpan(10), BotMovement.ToWire(position.Z));
		BinaryPrimitives.WriteInt16LittleEndian(array.AsSpan(12), BotMovement.HeadingToWire(heading));
		BinaryPrimitives.WriteInt16LittleEndian(array.AsSpan(15), Axis(controls, BotControls.A, -359, BotControls.D, 360));
		BinaryPrimitives.WriteInt16LittleEndian(array.AsSpan(19), Axis(controls, BotControls.W, -599, BotControls.S, 300));
		return array;
	}

	public static byte[] NormalAnimation(byte seat, PlayerNormalAnimation animation)
	{
		return new byte[5]
		{
			17,
			3,
			seat,
			0,
			(byte)animation
		};
	}

	public static byte[] Attack(byte seat, byte attackId)
	{
		byte[] obj = new byte[5] { 17, 3, 0, 1, 0 };
		obj[2] = seat;
		obj[4] = attackId;
		return obj;
	}

	public static byte[] Loaded(byte seat)
	{
		byte[] array = new byte[7];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 1283);
		BinaryPrimitives.WriteSingleLittleEndian(array.AsSpan(2), 1f);
		array[6] = seat;
		return array;
	}

	public static byte[] HitConfirmation(byte seat)
	{
		byte[] obj = new byte[4] { 21, 3, 0, 2 };
		obj[2] = seat;
		return obj;
	}

	public static byte[] Heartbeat(byte seat)
	{
		return new byte[4] { 19, 3, seat, 0 };
	}

	public static byte[] DamageReaction(byte seat, byte attackId, bool knockdown)
	{
		byte b;
		byte b2;
		if (!knockdown)
		{
			(b, b2) = attackId switch
			{
				8 => (15, 7), 
				1 => (11, 1), 
				10 => (13, 3), 
				_ => (1, 2), 
			};
		}
		else
		{
			b = 15;
			b2 = 7;
		}
		byte[] obj = new byte[7] { 17, 3, 0, 2, 0, 0, 0 };
		obj[2] = seat;
		obj[4] = b;
		obj[5] = b2;
		return obj;
	}

	public static byte[] Vitals(byte seat, int hp, int ap)
	{
		byte[] array = Event(seat, seat, 13, 12);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(14), seat);
		BinaryPrimitives.WriteSingleLittleEndian(array.AsSpan(18), hp);
		BinaryPrimitives.WriteSingleLittleEndian(array.AsSpan(22), ap);
		return array;
	}

	public static byte[] Death(byte seat, byte killerSeat)
	{
		byte[] array = Event(seat, seat, 17, 20);
		Span<byte> destination = array.AsSpan(14);
		BinaryPrimitives.WriteUInt32LittleEndian(destination, 1u);
		ref Span<byte> reference = ref destination;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(4, reference.Length - 4), killerSeat);
		reference = ref destination;
		BinaryPrimitives.WriteInt32LittleEndian(reference.Slice(8, reference.Length - 8), -1);
		reference = ref destination;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(16, reference.Length - 16), 3u);
		return array;
	}

	public static byte[] SpawnProtection(byte seat, bool expired)
	{
		byte[] array = Event(seat, seat, 54, 4);
		array[14] = (expired ? ((byte)1) : ((byte)0));
		return array;
	}

	public static bool TryReadMove(ReadOnlySpan<byte> body, out Tunnel925Pose pose)
	{
		pose = default(Tunnel925Pose);
		if (body.Length != 21 || BinaryPrimitives.ReadUInt16LittleEndian(body) != 778)
		{
			return false;
		}
		byte seat = (byte)(body[4] & 0x1F);
		ref ReadOnlySpan<byte> reference = ref body;
		float x = BotMovement.FromWire(reference.Slice(6, reference.Length - 6));
		reference = ref body;
		float y = BotMovement.FromWire(reference.Slice(8, reference.Length - 8));
		reference = ref body;
		BotVector position = new BotVector(x, y, BotMovement.FromWire(reference.Slice(10, reference.Length - 10)));
		reference = ref body;
		pose = new Tunnel925Pose(seat, position, BotMovement.HeadingFromWire(BinaryPrimitives.ReadInt16LittleEndian(reference.Slice(12, reference.Length - 12))));
		return true;
	}

	public static bool TryReadAnimation(ReadOnlySpan<byte> body, out byte seat, out PlayerAnimationKind kind, out byte animationId)
	{
		seat = 0;
		kind = PlayerAnimationKind.Normal;
		animationId = 0;
		if (body.Length != 5 || BinaryPrimitives.ReadUInt16LittleEndian(body) != 785 || body[3] > 1)
		{
			return false;
		}
		seat = body[2];
		kind = (PlayerAnimationKind)body[3];
		animationId = body[4];
		return true;
	}

	private static byte[] Event(byte sender, byte subject, ushort sub, int payloadLength)
	{
		byte[] array = new byte[14 + payloadLength];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 780);
		array[2] = sender;
		array[3] = 1;
		array[4] = subject;
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(6), sub);
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(8), 410);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(10), (uint)payloadLength);
		return array;
	}

	private static short Axis(BotControls controls, BotControls negative, short negativeValue, BotControls positive, short positiveValue)
	{
		if ((controls & negative) == 0)
		{
			if ((controls & positive) == 0)
			{
				return 0;
			}
			return positiveValue;
		}
		return negativeValue;
	}
}
