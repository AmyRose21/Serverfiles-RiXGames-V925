using System;

namespace RakionServer.World.Domain;

public static class Bot925Pilot
{
	public const float RunSpeed = 6f;

	public const float EngageRange = 2.4f;

	public const float AttackRange = 2.8f;

	public const float LeashRadius = 30f;

	public const float AnchorDistance = 10f;

	private const float AnchorArrival = 1f;

	private const float SlotRadius = 2.16f;

	private const float SlotArrival = 0.3f;

	public const float AnchorSpacing = 3f;

	public static BotVector AnchorAhead(BotVector humanPosition, float humanHeading, int botIndex = 0, int botCount = 1)
	{
		BotVector botVector = new BotVector(MathF.Sin(humanHeading), 0f, MathF.Cos(humanHeading));
		BotVector botVector2 = new BotVector(MathF.Cos(humanHeading), 0f, 0f - MathF.Sin(humanHeading));
		float num = ((float)botIndex - (float)(botCount - 1) / 2f) * 3f;
		return humanPosition + botVector * 10f + botVector2 * num;
	}

	public static Bot925Step Plan(BotVector self, float heading, BotVector anchor, Bot925Foe? foe, float elapsedSeconds, bool provoked = false)
	{
		float step = 6f * Math.Clamp(elapsedSeconds, 0f, 0.5f);
		if (foe.HasValue)
		{
			Bot925Foe valueOrDefault = foe.GetValueOrDefault();
			if (valueOrDefault.Position.HorizontalDistanceTo(anchor) <= 30f)
			{
				return Face(self, valueOrDefault, provoked, step);
			}
		}
		if (self.HorizontalDistanceTo(anchor) > 1f)
		{
			return Walk(self, anchor, anchor.Y, self.HorizontalDistanceTo(anchor) - 1f, step);
		}
		return new Bot925Step(self, heading, BotControls.None, Attack: false);
	}

	private static Bot925Step Face(BotVector self, Bot925Foe foe, bool provoked, float step)
	{
		BotVector botVector = new BotVector(MathF.Sin(foe.Heading), 0f, MathF.Cos(foe.Heading));
		BotVector botVector2 = foe.Position + botVector * 2.16f;
		float num = self.HorizontalDistanceTo(botVector2);
		if (num > 0.3f)
		{
			return Walk(self, botVector2, foe.Position.Y, num, step);
		}
		float num2 = self.HorizontalDistanceTo(foe.Position);
		return new Bot925Step(self with
		{
			Y = foe.Position.Y
		}, self.HeadingTo(foe.Position), BotControls.None, provoked && num2 <= 2.8f);
	}

	private static Bot925Step Walk(BotVector self, BotVector goal, float height, float remaining, float step)
	{
		float num = self.HeadingTo(goal);
		float num2 = MathF.Min(step, remaining);
		return new Bot925Step(self + new BotVector(MathF.Sin(num), 0f, MathF.Cos(num)) * num2 with
		{
			Y = height
		}, num, BotControls.W, Attack: false);
	}
}
