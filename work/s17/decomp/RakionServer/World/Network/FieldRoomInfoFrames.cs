using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;
using RakionServer.Common;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

public static class FieldRoomInfoFrames
{
	public static IReadOnlyList<byte[]> Responses(FieldRoomInfoSnapshot snapshot, bool staff)
	{
		if (!staff)
		{
			return new byte[1][] { Line(FormattableString.Invariant(FormattableStringFactory.Create("Sala N#{0} Master[{1}]", snapshot.Id, (snapshot.MasterCharacter.Length > 0) ? snapshot.MasterCharacter : "-"))) };
		}
		List<byte[]> list = new List<byte[]>(26);
		list.Add(Line(FormattableString.Invariant($"ID[{snapshot.Id}] Status[{snapshot.Status}]")));
		list.Add(Line($"Char[{snapshot.CreatorCharacter}] Title[{snapshot.Title}]"));
		list.Add(Line("Password[" + snapshot.Password + "]"));
		list.Add(Line(FormattableString.Invariant($"Level[{snapshot.MinLevel}~{snapshot.MaxLevel}] Basic[{snapshot.Basic}] Map[{snapshot.Map}] Mode[{snapshot.Mode}]")));
		list.Add(Line(FormattableString.Invariant($"Boss[{snapshot.Boss}] Tunneling[{snapshot.Tunneling}]")));
		list.Add(Line(FormattableString.Invariant($"OnVote[{snapshot.OnVote}] VotePos[{snapshot.VotePosition}] BanSlot[{snapshot.BanSlot}]")));
		List<byte[]> list2 = list;
		for (int i = 0; i < 20; i++)
		{
			FieldRoomInfoSlotSnapshot fieldRoomInfoSlotSnapshot = ((i < snapshot.Slots.Length) ? snapshot.Slots[i] : default(FieldRoomInfoSlotSnapshot));
			list2.Add(Line(FormattableString.Invariant($"Slot[{i}] ID[{fieldRoomInfoSlotSnapshot.UserId}] Status[{fieldRoomInfoSlotSnapshot.Status}] Auth[{fieldRoomInfoSlotSnapshot.Auth}] Vote[{fieldRoomInfoSlotSnapshot.Vote}]")));
		}
		return list2;
	}

	public static byte[] Line(string text)
	{
		using PacketWriter packetWriter = new PacketWriter();
		return packetWriter.WriteWord(34).WriteByte(0).WriteByte(0)
			.WriteBytes(GameText.GetBytes(text))
			.ToArray();
	}
}
