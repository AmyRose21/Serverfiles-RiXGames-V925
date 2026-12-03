using System;

namespace RakionServer.World.Domain;

public readonly record struct BotVector(float X, float Y, float Z)
{
	public float LengthSquared => X * X + Y * Y + Z * Z;

	public float Length => MathF.Sqrt(LengthSquared);

	public static readonly BotVector Zero = new BotVector(0f, 0f, 0f);

	public static BotVector operator +(BotVector a, BotVector b)
	{
		return new BotVector(a.X + b.X, a.Y + b.Y, a.Z + b.Z);
	}

	public static BotVector operator -(BotVector a, BotVector b)
	{
		return new BotVector(a.X - b.X, a.Y - b.Y, a.Z - b.Z);
	}

	public static BotVector operator *(BotVector a, float s)
	{
		return new BotVector(a.X * s, a.Y * s, a.Z * s);
	}

	public BotVector Normalized()
	{
		float length = Length;
		if (!(length <= 1E-06f))
		{
			return this * (1f / length);
		}
		return Zero;
	}

	public float HorizontalDistanceTo(BotVector other)
	{
		float num = X - other.X;
		float num2 = Z - other.Z;
		return MathF.Sqrt(num * num + num2 * num2);
	}

	public float HeadingTo(BotVector other)
	{
		return MathF.Atan2(other.X - X, other.Z - Z);
	}
}
