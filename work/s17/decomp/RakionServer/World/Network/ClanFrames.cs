using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.Text;
using RakionServer.Common;
using RakionServer.World.Database;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class ClanFrames
{
	private delegate void BodyWriter(Span<byte> body);

	public const int NameField = 13;

	public const int TextField = 201;

	public const ushort LeftNotice = 271;

	public const ushort DisbandedNotice = 272;

	public const ushort ExpelledNotice = 273;

	public static bool TryReadName(ReadOnlySpan<byte> payload, int offset, out string name)
	{
		name = "";
		if (payload.Length < offset + 13)
		{
			return false;
		}
		ReadOnlySpan<byte> span = payload.Slice(offset, 13);
		int num = span.IndexOf<byte>(0);
		if (num < 0)
		{
			return false;
		}
		ReadOnlySpan<byte> readOnlySpan = span.Slice(0, num);
		for (int i = 0; i < readOnlySpan.Length; i++)
		{
			byte b = readOnlySpan[i];
			if ((b < 33 || b > 126) ? true : false)
			{
				return false;
			}
		}
		name = Encoding.ASCII.GetString(span.Slice(0, num));
		return true;
	}

	public static bool TryReadText(ReadOnlySpan<byte> payload, out string text)
	{
		text = "";
		if (payload.Length < 1)
		{
			return false;
		}
		ReadOnlySpan<byte> span = payload.Slice(0, Math.Min(payload.Length, 201));
		int num = span.IndexOf<byte>(0);
		if (num < 0)
		{
			num = Math.Min(span.Length, 200);
		}
		text = GameText.OrOriginal(Encoding.Latin1).GetString(span.Slice(0, Math.Min(num, 200)));
		return true;
	}

	public static byte[] NameCheck(byte status, string name, byte cell)
	{
		string name2 = name;
		return Frame(253, 15, delegate(Span<byte> body)
		{
			body[0] = status;
			WriteName(body.Slice(1, body.Length - 1), name2);
			body[14] = cell;
		});
	}

	public static byte[] Created(byte status, string name, ClanEmblem emblem, byte cell)
	{
		string name2 = name;
		return Frame(254, 18, delegate(Span<byte> body)
		{
			body[0] = status;
			WriteName(body.Slice(1, body.Length - 1), name2);
			body[14] = emblem.Background;
			body[15] = emblem.Ribbon;
			body[16] = emblem.Pattern;
			body[17] = cell;
		});
	}

	public static byte[] Renamed(byte status, string name, byte cell)
	{
		string name2 = name;
		return Frame(268, 15, delegate(Span<byte> body)
		{
			body[0] = status;
			WriteName(body.Slice(1, body.Length - 1), name2);
			body[14] = cell;
		});
	}

	public static byte[] EmblemChanged(byte status, ClanEmblem emblem, byte cell)
	{
		return Frame(269, 5, delegate(Span<byte> body)
		{
			body[0] = status;
			body[1] = emblem.Background;
			body[2] = emblem.Ribbon;
			body[3] = emblem.Pattern;
			body[4] = cell;
		});
	}

	public static byte[] RenameNotice(string newName, string oldName)
	{
		string newName2 = newName;
		string oldName2 = oldName;
		return Frame(275, 26, delegate(Span<byte> body)
		{
			WriteName(body, newName2);
			WriteName(body.Slice(13, body.Length - 13), oldName2);
		});
	}

	public static byte[] EmblemNotice(ClanEmblem emblem)
	{
		return Frame(276, 3, delegate(Span<byte> body)
		{
			body[0] = emblem.Background;
			body[1] = emblem.Ribbon;
			body[2] = emblem.Pattern;
		});
	}

	public static byte[] Sheet(ClanSheet sheet)
	{
		ClanSheet sheet2 = sheet;
		return Frame(250, 55, delegate(Span<byte> body)
		{
			WriteSheet(body, sheet2);
		});
	}

	public static byte[] PageReady()
	{
		return Frame(251, 1, delegate
		{
		});
	}

	public static byte[] PageClosed(byte status = 0)
	{
		return Frame(252, 1, delegate(Span<byte> body)
		{
			body[0] = status;
		});
	}

	public static byte[] Text(bool intro, string text)
	{
		string text2 = text;
		return Frame((ushort)(intro ? 256 : 255), 201, delegate(Span<byte> body)
		{
			WriteText(body, text2);
		});
	}

	public static byte[] Activity(IReadOnlyList<ClanActivity> entries)
	{
		IReadOnlyList<ClanActivity> entries2 = entries;
		return Frame(257, 70, delegate(Span<byte> body)
		{
			for (int i = 0; i < entries2.Count && i < 5; i++)
			{
				int num = i * 14;
				WriteName(body.Slice(num, body.Length - num), entries2[i].Name);
				body[i * 14 + 13] = entries2[i].Type;
			}
		});
	}

	public static byte[] Members(IReadOnlyList<ClanMember> members)
	{
		using PacketWriter packetWriter = new PacketWriter();
		packetWriter.WriteWord(120).WriteByte(0).WriteWord(members.Count);
		foreach (ClanMember member in members)
		{
			if (Encoding.ASCII.GetByteCount(member.Account) > 16 || Encoding.ASCII.GetByteCount(member.Name) > 12)
			{
				throw new ArgumentException("Miembro fuera de los límites v925.", "members");
			}
			packetWriter.WriteCString(member.Account).WriteCString(member.Name).WriteByte(member.Grade);
		}
		return packetWriter.ToArray();
	}

	public static byte[] MembersStatus(byte status)
	{
		return Frame(120, 1, delegate(Span<byte> body)
		{
			body[0] = status;
		});
	}

	public static byte[] Left(byte status)
	{
		return Frame(258, 1, delegate(Span<byte> body)
		{
			body[0] = status;
		});
	}

	public static byte[] Kicked(byte status, string name)
	{
		string name2 = name;
		return Frame(259, 14, delegate(Span<byte> body)
		{
			body[0] = status;
			WriteName(body.Slice(1, body.Length - 1), name2);
		});
	}

	public static byte[] GradeSet(byte status, string name, byte grade)
	{
		string name2 = name;
		return Frame(260, 15, delegate(Span<byte> body)
		{
			body[0] = status;
			WriteName(body.Slice(1, body.Length - 1), name2);
			body[14] = grade;
		});
	}

	public static byte[] Requests(byte status, IReadOnlyList<ClanApplicant> applicants)
	{
		IReadOnlyList<ClanApplicant> applicants2 = applicants;
		return Frame(261, 301, delegate(Span<byte> body)
		{
			body[0] = status;
			for (int i = 0; i < applicants2.Count && i < 20; i++)
			{
				ref Span<byte> reference = ref body;
				int num = 1 + i * 15;
				Span<byte> span = reference.Slice(num, reference.Length - num);
				span[0] = applicants2[i].Class;
				reference = ref span;
				WriteName(reference.Slice(1, reference.Length - 1), applicants2[i].Name);
				span[14] = applicants2[i].Level;
			}
		});
	}

	public static byte[] RequestDecided(byte status, string name)
	{
		string name2 = name;
		return Frame(262, 14, delegate(Span<byte> body)
		{
			body[0] = status;
			WriteName(body.Slice(1, body.Length - 1), name2);
		});
	}

	public static byte[] TextSaved(bool intro, byte status)
	{
		return Frame((ushort)(intro ? 264 : 263), 1, delegate(Span<byte> body)
		{
			body[0] = status;
		});
	}

	public static byte[] Ranking(byte status, IReadOnlyList<ClanRankEntry> entries)
	{
		IReadOnlyList<ClanRankEntry> entries2 = entries;
		return Frame(265, 201, delegate(Span<byte> body)
		{
			body[0] = status;
			for (int i = 0; i < entries2.Count && i < 10; i++)
			{
				ref Span<byte> reference = ref body;
				int num = 1 + i * 20;
				Span<byte> destination = reference.Slice(num, reference.Length - num);
				BinaryPrimitives.WriteUInt32LittleEndian(destination, entries2[i].Position);
				destination[4] = entries2[i].Emblem.Background;
				destination[5] = entries2[i].Emblem.Ribbon;
				destination[6] = entries2[i].Emblem.Pattern;
				reference = ref destination;
				WriteName(reference.Slice(7, reference.Length - 7), entries2[i].Name);
			}
		});
	}

	public static byte[] SearchResult(byte status, ClanSheet? sheet)
	{
		ClanSheet sheet2 = sheet;
		return Frame(266, 256, delegate(Span<byte> body)
		{
			body[0] = status;
			if (!(sheet2 == null))
			{
				WriteSheet(body, sheet2);
				WriteText(body.Slice(55, body.Length - 55), sheet2.Intro);
			}
		});
	}

	public static byte[] Applied(byte status)
	{
		return Frame(267, 1, delegate(Span<byte> body)
		{
			body[0] = status;
		});
	}

	public static byte[] JoinedNotice(string name, string clan)
	{
		string name2 = name;
		string clan2 = clan;
		return Frame(270, 26, delegate(Span<byte> body)
		{
			WriteName(body, name2);
			WriteName(body.Slice(13, body.Length - 13), clan2);
		});
	}

	public static byte[] MemberNotice(ushort opcode, string name)
	{
		string name2 = name;
		return Frame(opcode, 13, delegate(Span<byte> body)
		{
			WriteName(body, name2);
		});
	}

	public static byte[] GradeNotice(string name, byte grade)
	{
		string name2 = name;
		return Frame(274, 14, delegate(Span<byte> body)
		{
			WriteName(body, name2);
			body[13] = grade;
		});
	}

	public static byte[] RejectedNotice(string name, string clan)
	{
		string name2 = name;
		string clan2 = clan;
		return Frame(277, 26, delegate(Span<byte> body)
		{
			WriteName(body, name2);
			WriteName(body.Slice(13, body.Length - 13), clan2);
		});
	}

	public static byte[] WarCreated(byte world, ushort room, string clan)
	{
		string clan2 = clan;
		return Frame(296, 16, delegate(Span<byte> body)
		{
			body[0] = world;
			ref Span<byte> reference = ref body;
			BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(1, reference.Length - 1), room);
			reference = ref body;
			WriteName(reference.Slice(3, reference.Length - 3), clan2);
		});
	}

	public static byte[] WarResult(string winner, string loser)
	{
		string winner2 = winner;
		string loser2 = loser;
		return Frame(297, 26, delegate(Span<byte> body)
		{
			WriteName(body, winner2);
			WriteName(body.Slice(13, body.Length - 13), loser2);
		});
	}

	public static byte[] ShopResult(byte status)
	{
		return Frame(294, 1, delegate(Span<byte> body)
		{
			body[0] = status;
		});
	}

	public static byte[] MemberPoints(uint points)
	{
		return Frame(295, 4, delegate(Span<byte> body)
		{
			BinaryPrimitives.WriteUInt32LittleEndian(body, points);
		});
	}

	public static byte[] ClanPoints(uint points)
	{
		return Frame(342, 5, delegate(Span<byte> body)
		{
			BinaryPrimitives.WriteUInt32LittleEndian(body.Slice(1, body.Length - 1), points);
		});
	}

	private static void WriteSheet(Span<byte> body, ClanSheet sheet)
	{
		ref Span<byte> reference = ref body;
		WriteName(reference.Slice(1, reference.Length - 1), sheet.Name);
		reference = ref body;
		WriteName(reference.Slice(14, reference.Length - 14), sheet.Master);
		body[27] = (byte)Math.Clamp(sheet.Members, 0, 99);
		reference = ref body;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(28, reference.Length - 28), sheet.Rank);
		reference = ref body;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(32, reference.Length - 32), sheet.Win);
		reference = ref body;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(36, reference.Length - 36), sheet.Lose);
		reference = ref body;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(40, reference.Length - 40), sheet.Draw);
		reference = ref body;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(44, reference.Length - 44), sheet.Exp);
		body[48] = sheet.Emblem.Background;
		body[49] = sheet.Emblem.Ribbon;
		body[50] = sheet.Emblem.Pattern;
		reference = ref body;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(51, reference.Length - 51), sheet.Point);
	}

	private static void WriteName(Span<byte> target, string name)
	{
		int bytes = Encoding.ASCII.GetBytes((name.Length > 12) ? name.Substring(0, 12) : name, target.Slice(0, 12));
		target[bytes] = 0;
	}

	private static void WriteText(Span<byte> target, string text)
	{
		GameText.Write(text, target.Slice(0, 200), GameText.OrOriginal(Encoding.Latin1));
	}

	private static byte[] Frame(ushort opcode, int length, BodyWriter write)
	{
		byte[] array = new byte[2 + Math.Max(length, 2)];
		BinaryPrimitives.WriteUInt16LittleEndian(array, opcode);
		write(array.AsSpan(2, length));
		return array;
	}
}
