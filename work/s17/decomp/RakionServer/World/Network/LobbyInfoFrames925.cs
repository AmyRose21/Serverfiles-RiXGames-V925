using System;
using System.Buffers.Binary;
using System.Linq;
using System.Text;

namespace RakionServer.World.Network;

public static class LobbyInfoFrames925
{
	public const ushort DetailOpcode = 286;

	public const ushort MasterApprenticeOpcode = 324;

	public const int NameLength = 13;

	public const int DetailBodyLength = 107;

	public const int MasterApprenticeBodyLength = 88;

	public const byte Ok = 0;

	public const byte Failed = 1;

	private static readonly byte[] RankOrder = new byte[5] { 5, 4, 3, 2, 1 };

	public static bool TryParseDetailRequest(ReadOnlySpan<byte> payload, out string name)
	{
		ReadOnlySpan<byte> readOnlySpan = payload.Slice(0, Math.Min(payload.Length, 13));
		int num = readOnlySpan.IndexOf<byte>(0);
		name = Encoding.ASCII.GetString((num >= 0) ? readOnlySpan.Slice(0, num) : readOnlySpan).Trim();
		return name.Length > 0;
	}

	public static byte[] Detail(PlayerDetail925 detail)
	{
		byte[] array = new byte[109];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 286);
		Span<byte> body = array.AsSpan(2);
		body[0] = 0;
		byte[] bytes = Encoding.ASCII.GetBytes(detail.Name);
		Span<byte> span = bytes.AsSpan(0, Math.Min(bytes.Length, 12));
		ref Span<byte> reference = ref body;
		span.CopyTo(reference.Slice(1, reference.Length - 1));
		body[14] = detail.Class;
		body[15] = detail.Level;
		body[16] = detail.Advance;
		WriteU32(body, 17, detail.Exp);
		reference = ref body;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(21, reference.Length - 21), detail.CreatedUnix);
		for (int i = 0; i < RankOrder.Length; i++)
		{
			byte rank = RankOrder[i];
			WriteU32(body, 25 + i * 4, detail.StageRanks.Skip(1).Count((byte r) => r == rank));
		}
		WriteU32(body, 45, detail.TotalRank);
		WriteU32(body, 49, detail.ClassRank);
		WriteU32(body, 53, detail.Win);
		WriteU32(body, 57, detail.Lose);
		WriteU32(body, 61, detail.Draw);
		WriteU32(body, 65, detail.Zombie.Ranking);
		WriteU32(body, 69, detail.Zombie.Points);
		WriteU32(body, 73, detail.Zombie.SurvivorWins);
		WriteU32(body, 77, detail.Zombie.ZombieWins);
		WriteU32(body, 81, detail.Zombie.Losses);
		return array;
	}

	public static byte[] DetailFailed()
	{
		byte[] array = new byte[109];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 286);
		array[2] = 1;
		return array;
	}

	public static byte[] MasterApprenticeEmpty()
	{
		byte[] array = new byte[90];
		BinaryPrimitives.WriteUInt16LittleEndian(array, 324);
		array[2] = 0;
		return array;
	}

	private static void WriteU32(Span<byte> body, int offset, int value)
	{
		BinaryPrimitives.WriteUInt32LittleEndian(body.Slice(offset, body.Length - offset), (uint)Math.Max(0, value));
	}
}
