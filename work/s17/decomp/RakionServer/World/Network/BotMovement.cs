using System;
using System.Buffers.Binary;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class BotMovement
{
	public const ushort MoveType = 778;

	public const int MoveSize = 26;

	public const float PositionScale = 100f;

	public const ushort AttackType = 785;

	public const int AttackSize = 10;

	private const byte DamageReactionTerminator = 1;

	public static byte[] SynthesizeMove(byte seat, BotVector position, float heading, uint sequence, PlayerActionState state = PlayerActionState.Normal, ushort deltaMs = 150)
	{
		byte[] array = new byte[26];
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(0), 778);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), sequence);
		array[6] = seat;
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(7), deltaMs);
		array[9] = (byte)(seat | ((uint)state << 5));
		array[10] = 0;
		BinaryPrimitives.WriteInt16LittleEndian(array.AsSpan(11), ToWire(position.X));
		BinaryPrimitives.WriteInt16LittleEndian(array.AsSpan(13), ToWire(position.Y));
		BinaryPrimitives.WriteInt16LittleEndian(array.AsSpan(15), ToWire(position.Z));
		BinaryPrimitives.WriteInt16LittleEndian(array.AsSpan(17), HeadingToWire(heading));
		array[19] = 0;
		BinaryPrimitives.WriteInt16LittleEndian(array.AsSpan(22), 0);
		BinaryPrimitives.WriteInt16LittleEndian(array.AsSpan(24), 0);
		return array;
	}

	public static byte[] SynthesizeKeystate(byte seat, uint sequence, bool moving)
	{
		byte[] array = new byte[14];
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(0), 783);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), sequence);
		array[6] = seat;
		array[7] = seat;
		array[8] = 8;
		array[10] = 1;
		array[12] = 0;
		array[13] = (byte)(moving ? 1 : 3);
		return array;
	}

	public static byte[] SynthesizeNormalAnimation(byte seat, uint sequence, PlayerNormalAnimation animation)
	{
		byte[] array = CreateAnimationHeader(seat, sequence);
		array[8] = 0;
		array[9] = (byte)animation;
		return array;
	}

	public static PlayerNormalAnimation AnimationForControls(BotControls controls)
	{
		if ((controls & BotControls.Space) != 0)
		{
			return PlayerNormalAnimation.Jump;
		}
		return (controls & (BotControls.W | BotControls.A | BotControls.S | BotControls.D)) switch
		{
			BotControls.W => PlayerNormalAnimation.MoveForward, 
			BotControls.S => PlayerNormalAnimation.MoveBackward, 
			BotControls.A => PlayerNormalAnimation.MoveLeft, 
			BotControls.D => PlayerNormalAnimation.MoveRight, 
			BotControls.W | BotControls.A => PlayerNormalAnimation.MoveForwardLeft, 
			BotControls.W | BotControls.D => PlayerNormalAnimation.MoveForwardRight, 
			BotControls.A | BotControls.S => PlayerNormalAnimation.MoveBackwardLeft, 
			BotControls.S | BotControls.D => PlayerNormalAnimation.MoveBackwardRight, 
			_ => PlayerNormalAnimation.Stand, 
		};
	}

	public static byte[] SynthesizeAttack(byte seat, uint sequence, byte animationId)
	{
		byte[] array = CreateAnimationHeader(seat, sequence);
		array[8] = 1;
		array[9] = animationId;
		return array;
	}

	public static byte[] SynthesizeDamage(byte seat, uint sequence, BotDamageReaction reaction)
	{
		byte[] array = new byte[12];
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(0), 785);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), sequence);
		array[6] = seat;
		array[7] = seat;
		array[8] = 2;
		ref byte reference = ref array[9];
		ref byte reference2 = ref array[10];
		(reference, reference2) = reaction switch
		{
			BotDamageReaction.StaggerA => (1, 2), 
			BotDamageReaction.StaggerB => (2, 1), 
			_ => (15, 7), 
		};
		array[11] = 1;
		return array;
	}

	private static byte[] CreateAnimationHeader(byte seat, uint sequence)
	{
		byte[] array = new byte[10];
		BinaryPrimitives.WriteUInt16LittleEndian(array.AsSpan(0), 785);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), sequence);
		array[6] = seat;
		array[7] = seat;
		return array;
	}

	public static bool TryReadPose(ReadOnlySpan<byte> packet, out BotVector position, out float heading)
	{
		position = default(BotVector);
		heading = 0f;
		if (packet.Length < 26 || BinaryPrimitives.ReadUInt16LittleEndian(packet) != 778)
		{
			return false;
		}
		ref ReadOnlySpan<byte> reference = ref packet;
		float x = FromWire(reference.Slice(11, reference.Length - 11));
		reference = ref packet;
		float y = FromWire(reference.Slice(13, reference.Length - 13));
		reference = ref packet;
		position = new BotVector(x, y, FromWire(reference.Slice(15, reference.Length - 15)));
		reference = ref packet;
		heading = HeadingFromWire(BinaryPrimitives.ReadInt16LittleEndian(reference.Slice(17, reference.Length - 17)));
		return true;
	}

	public static bool TryReadPosition(ReadOnlySpan<byte> packet, out BotVector position)
	{
		float heading;
		return TryReadPose(packet, out position, out heading);
	}

	internal static short ToWire(float value)
	{
		return (short)Math.Clamp(MathF.Round(value * 100f), -32768f, 32767f);
	}

	internal static float FromWire(ReadOnlySpan<byte> value)
	{
		return (float)BinaryPrimitives.ReadInt16LittleEndian(value) / 100f;
	}

	internal static float HeadingFromWire(short degrees)
	{
		return NormalizeRadians((float)degrees * (float)Math.PI / 180f + (float)Math.PI);
	}

	internal static short HeadingToWire(float radians)
	{
		float num;
		for (num = (radians + (float)Math.PI) * 180f / (float)Math.PI; num > 180f; num -= 360f)
		{
		}
		for (; num < -180f; num += 360f)
		{
		}
		return (short)MathF.Round(num);
	}

	private static float NormalizeRadians(float radians)
	{
		while (radians > (float)Math.PI)
		{
			radians -= (float)Math.PI * 2f;
		}
		while (radians < -(float)Math.PI)
		{
			radians += (float)Math.PI * 2f;
		}
		return radians;
	}
}
