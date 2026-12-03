using System;
using System.Buffers.Binary;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class ServerCombatDatagrams
{
	private readonly record struct CombatEventEnvelope(byte SourceSeat, byte TargetSeat, uint Sequence, uint EventId);

	private const byte PlayerRoute = 1;

	private const byte MeleeDamageType = 11;

	private const byte KnockdownMotionType = 4;

	public static byte[] Damage(ServerDamageEvent value)
	{
		byte[] array = new byte[40];
		BinaryPrimitives.WriteUInt32LittleEndian(array, value.VictimSeat);
		array[4] = 11;
		array[5] = 4;
		BinaryPrimitives.WriteSingleLittleEndian(array.AsSpan(8), value.Damage);
		WriteVector(array.AsSpan(16), value.Direction);
		WriteVector(array.AsSpan(28), value.Direction);
		return BuildEvent(new CombatEventEnvelope(value.AttackerSeat, value.VictimSeat, value.Sequence, 26279947u), array);
	}

	public static byte[] Vitals(ServerVitalsEvent value, PlayerCombatVitals vitals)
	{
		return Vitals(value, vitals.Hp, vitals.Ap);
	}

	public static byte[] Vitals(ServerVitalsEvent value, int hp, int ap)
	{
		byte[] array = new byte[12];
		BinaryPrimitives.WriteUInt32LittleEndian(array, value.VictimSeat);
		BinaryPrimitives.WriteSingleLittleEndian(array.AsSpan(4), hp);
		BinaryPrimitives.WriteSingleLittleEndian(array.AsSpan(8), ap);
		return BuildEvent(new CombatEventEnvelope(value.SourceSeat, value.VictimSeat, value.Sequence, 26279948u), array);
	}

	public static byte[] Death(ServerDeathEvent value)
	{
		byte[] array = new byte[12];
		WriteVector(array, value.Direction);
		return BuildEvent(new CombatEventEnvelope(value.AttackerSeat, value.VictimSeat, value.Sequence, 26279958u), array);
	}

	public static byte[] Respawn(byte victimSeat, uint sequence)
	{
		return BuildEvent(new CombatEventEnvelope(victimSeat, victimSeat, sequence, 26279959u), default(ReadOnlySpan<byte>));
	}

	private static byte[] BuildEvent(CombatEventEnvelope envelope, ReadOnlySpan<byte> payload)
	{
		byte[] array = new byte[19 + payload.Length];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 33548);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(2), envelope.Sequence);
		array[6] = envelope.SourceSeat;
		array[7] = envelope.SourceSeat;
		array[8] = 1;
		array[9] = envelope.TargetSeat;
		array[10] = 0;
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(11), envelope.EventId);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(15), (uint)payload.Length);
		payload.CopyTo(array.AsSpan(19));
		return array;
	}

	private static void WriteVector(Span<byte> destination, BotVector vector)
	{
		BinaryPrimitives.WriteSingleLittleEndian(destination, vector.X);
		ref Span<byte> reference = ref destination;
		BinaryPrimitives.WriteSingleLittleEndian(reference.Slice(4, reference.Length - 4), vector.Y);
		reference = ref destination;
		BinaryPrimitives.WriteSingleLittleEndian(reference.Slice(8, reference.Length - 8), vector.Z);
	}
}
