using System;
using System.Buffers.Binary;
using System.Net;
using System.Text;
using RakionServer.World.Domain;

namespace RakionServer.World.Network;

internal static class RoomPlayerBlock925
{
	public readonly record struct Identity(string Name, string Clan, byte CharClass, byte Level, ClanEmblem Emblem = default(ClanEmblem), byte LadderLevel = 0, byte LadderRank = 0);

	public const int Length = 1366;

	public const int TextLength = 13;

	public const int AccountGradeOffset = 6;

	public const byte PlayerRole = 0;

	public const byte ObserverRole = 1;

	public const byte GmRole = 52;

	public const int NameOffset = 7;

	public const int ClanOffset = 20;

	public const int ObservedEndpointOffset = 34;

	public const int AdvertisedEndpointOffset = 40;

	public const int ClassOffset = 50;

	public const int LevelOffset = 52;

	public const int ItemsOffset = 78;

	public const int ItemRowLength = 56;

	public const int ItemRowCount = 23;

	private const int BotCompatibilityPort = 1183;

	public const int EmblemOffset = 47;

	public const int LadderLevelOffset = 58;

	public const int LadderRankOffset = 59;

	public static byte[] Build(ushort roomWord, Identity who, IPEndPoint? observed, IPEndPoint? advertised, ReadOnlySpan<byte> itemRows = default(ReadOnlySpan<byte>))
	{
		if (!itemRows.IsEmpty && itemRows.Length != 1288)
		{
			throw new ArgumentException("El bloque de jugador lleva 23 filas de 56 B.", "itemRows");
		}
		byte[] array = new byte[1366];
		BinaryPrimitives.WriteUInt16LittleEndian(array, roomWord);
		array[6] = 0;
		WriteText(array.AsSpan(7, 13), who.Name);
		if (who.Emblem.IsDrawable)
		{
			WriteText(array.AsSpan(20, 13), who.Clan);
			array[47] = who.Emblem.Background;
			array[48] = who.Emblem.Ribbon;
			array[49] = who.Emblem.Pattern;
		}
		WriteEndpoint(array.AsSpan(34), observed);
		WriteEndpoint(array.AsSpan(40), advertised ?? observed);
		array[50] = who.CharClass;
		array[52] = who.Level;
		array[58] = who.LadderLevel;
		array[59] = who.LadderRank;
		itemRows.CopyTo(array.AsSpan(78));
		return array;
	}

	public static byte[] ForBot(ushort roomWord, BotPlayer bot)
	{
		IPEndPoint iPEndPoint = new IPEndPoint(IPAddress.Loopback, 1183);
		return Build(roomWord, new Identity(bot.Name, "", bot.CharClass, bot.Level, default(ClanEmblem), 0, 0), iPEndPoint, iPEndPoint);
	}

	private static void WriteText(Span<byte> field, string text)
	{
		byte[] bytes = Encoding.ASCII.GetBytes(text ?? "");
		bytes.AsSpan(0, Math.Min(bytes.Length, field.Length - 1)).CopyTo(field);
	}

	private static void WriteEndpoint(Span<byte> destination, IPEndPoint? endpoint)
	{
		if (endpoint != null)
		{
			endpoint.Address.MapToIPv4().GetAddressBytes().CopyTo(destination);
			BinaryPrimitives.WriteUInt16BigEndian(destination.Slice(4, destination.Length - 4), (ushort)endpoint.Port);
		}
	}
}
