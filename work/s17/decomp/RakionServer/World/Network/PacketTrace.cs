using System;
using System.Buffers.Binary;
using System.IO;
using System.Text;
using RakionServer.Common;

namespace RakionServer.World.Network;

internal static class PacketTrace
{
	private const int MaxHexBytes = 512;

	private static readonly object Gate = new object();

	private static bool _configured;

	private static bool _enabled;

	private static string _path = "";

	public static bool Enabled
	{
		get
		{
			EnsureConfigured();
			return _enabled;
		}
	}

	public static string FilePath
	{
		get
		{
			EnsureConfigured();
			return _path;
		}
	}

	public static bool LenientUnknownOpcodes
	{
		get
		{
			bool flag;
			switch (Environment.GetEnvironmentVariable("RAKION_LENIENT_OPCODES"))
			{
			case "0":
			case "false":
			case "FALSE":
			case "no":
				flag = true;
				goto IL_0048;
			default:
				flag = false;
				goto IL_0048;
			case null:
				{
					return true;
				}
				IL_0048:
				return !flag;
			}
		}
	}

	private static void EnsureConfigured()
	{
		if (_configured)
		{
			return;
		}
		lock (Gate)
		{
			if (!_configured)
			{
				bool flag;
				bool enabled;
				switch (Environment.GetEnvironmentVariable("RAKION_PACKET_TRACE"))
				{
				case "0":
				case "false":
				case "FALSE":
				case "no":
					flag = true;
					goto IL_006e;
				default:
					flag = false;
					goto IL_006e;
				case null:
					{
						enabled = true;
						break;
					}
					IL_006e:
					enabled = !flag;
					break;
				}
				_enabled = enabled;
				_path = Environment.GetEnvironmentVariable("RAKION_PACKET_TRACE_FILE") ?? "";
				if (_path.Length == 0)
				{
					string filePath = Log.FilePath;
					_path = Path.Combine(string.IsNullOrWhiteSpace(filePath) ? Environment.CurrentDirectory : (Path.GetDirectoryName(Path.GetFullPath(filePath)) ?? Environment.CurrentDirectory), "packets.log");
				}
				_configured = true;
			}
		}
	}

	public static void Start()
	{
		if (!Enabled)
		{
			return;
		}
		try
		{
			string directoryName = Path.GetDirectoryName(FilePath);
			if (!string.IsNullOrEmpty(directoryName))
			{
				Directory.CreateDirectory(directoryName);
			}
			string text = string.Format("{0:yyyy-MM-dd HH:mm:ss} == traza iniciada (opcodes desconocidos tolerados={1}) ==", DateTime.Now, LenientUnknownOpcodes ? "sí" : "no");
			lock (Gate)
			{
				File.AppendAllText(FilePath, text + Environment.NewLine, Encoding.UTF8);
			}
		}
		catch (Exception)
		{
		}
	}

	public static void Client(ClientSession session, ushort opcode, ushort seq, byte[] payload, int wireBytes)
	{
		if (Enabled)
		{
			string name = WorldHandlers.OpName(opcode);
			bool flag = WorldHandlers.AcceptsOpcode(opcode);
			Write(session, "C->S", opcode, name, flag ? "handler" : "SIN-HANDLER", seq, wireBytes, payload, DescribeClient(opcode, payload));
		}
	}

	public static void ServerLobby(ClientSession session, byte[] plaintext)
	{
		if (Enabled && plaintext.Length >= 3)
		{
			bool flag = plaintext.Length == 3;
			ushort opcode = (flag ? plaintext[0] : BinaryPrimitives.ReadUInt16LittleEndian(plaintext));
			ushort seq = (flag ? plaintext[1] : BinaryPrimitives.ReadUInt16LittleEndian(plaintext.AsSpan(2)));
			byte[] payload = ((!flag) ? plaintext.AsSpan(4).ToArray() : new byte[1] { plaintext[2] });
			Write(session, "S->C", opcode, ServerName(opcode), flag ? "lobby1" : "lobby", seq, plaintext.Length, payload, DescribeServer(opcode, plaintext, flag));
		}
	}

	public static void ServerField(ClientSession session, ushort messageType, byte[] data)
	{
		if (Enabled)
		{
			Write(session, "S->C", messageType, ServerName(messageType), "field", 0, data.Length, data, $"msgType=0x{messageType:X2}");
		}
	}

	private static string DescribeClient(ushort opcode, byte[] payload)
	{
		switch (opcode)
		{
		case 46:
		{
			if (InventoryBuyRequest.TryParse925(payload, out var request6))
			{
				return $"buy item={request6.ItemId} moneda={(request6.PaysGold ? "oro" : "cash")} cupon={request6.CouponFlag}/{request6.CouponSlot}";
			}
			break;
		}
		case 49:
		{
			if (InventoryMoveRequest.TryParse(payload, out var request2))
			{
				return $"move ({request2.SourceType}:{request2.SourceSlot}) -> ({request2.DestinationType}:{request2.DestinationSlot})";
			}
			break;
		}
		case 214:
		{
			if (ItemUseRequest.TryParse(payload, out var request4))
			{
				return $"use slot={request4.Slot} item={request4.ItemId}";
			}
			break;
		}
		case 233:
		{
			if (MegaphoneRequest.TryParse(payload, out var request7))
			{
				return $"megaphone slot={request7.Slot} item={request7.ItemId} len={request7.Text.Length}";
			}
			break;
		}
		case 289:
		{
			if (ParsHammerRequest.TryParse(payload, out var request5))
			{
				return $"pars hammer {request5.HammerItemId}@{request5.HammerSlot} -> {request5.TargetItemId}@{request5.TargetSlot}";
			}
			break;
		}
		case 107:
			return "present peek";
		case 108:
		{
			if (PresentAcceptRequest.TryParse(payload, out var request3))
			{
				return $"present accept pending={request3.PendingId} slot={request3.Slot}";
			}
			break;
		}
		case 109:
		{
			if (PresentDisposeRequest.TryParse(payload, out var request))
			{
				return $"present dispose pending={request.PendingId}";
			}
			break;
		}
		}
		if (payload.Length != 0)
		{
			return $"{payload.Length}B";
		}
		return "vacío";
	}

	private static string DescribeServer(ushort opcode, byte[] plaintext, bool byteOpcode)
	{
		if (byteOpcode)
		{
			if (opcode == 214)
			{
				return $"use result status={plaintext[2]}";
			}
			return $"{plaintext.Length}B";
		}
		switch (opcode)
		{
		case 46:
			if (plaintext.Length >= 5)
			{
				return $"purchase status={plaintext[2]} item={BinaryPrimitives.ReadUInt16LittleEndian(plaintext.AsSpan(3))}";
			}
			break;
		case 49:
			if (plaintext.Length >= 9)
			{
				return $"move status={plaintext[2]} src={plaintext[3]}:{plaintext[4]} lvl={plaintext[5]} dst={plaintext[6]}:{plaintext[7]} lvl={plaintext[8]}";
			}
			break;
		case 231:
			if (plaintext.Length >= 3)
			{
				return $"storage snapshot items={plaintext[2]}";
			}
			break;
		}
		if (plaintext.Length > 4)
		{
			return $"{plaintext.Length - 4}B";
		}
		return "vacío";
	}

	private static string ServerName(ushort opcode)
	{
		return opcode switch
		{
			20 => "PurchaseAck", 
			46 => "PurchaseResult", 
			49 => "MoveResult", 
			214 => "UseItemResult", 
			226 => "StorageCellCleared", 
			227 => "Gold", 
			231 => "StorageSnapshot", 
			233 => "MegaphoneResult", 
			289 => "ParsHammerResult", 
			285 => "ComposeResult", 
			330 => "ComposeRemoveResult", 
			337 => "ExtractResult", 
			334 => "GachaDrawResult", 
			335 => "GachaPreviewResult", 
			340 => "GachaTickets", 
			196 => "EventConfig", 
			215 => "LimitedSaleListResult", 
			216 => "LimitedSaleItems", 
			217 => "LimitedSaleRecountResult", 
			218 => "LimitedSaleRecount", 
			219 => "LimitedSaleState", 
			190 => "ItemChangeResult", 
			189 => "ClassChangeResult", 
			155 => "PostStampResult", 
			359 => "PostStampDailyLimit", 
			234 => "MegaphoneBroadcast", 
			244 => "Balances", 
			_ => $"srv0x{opcode:X2}", 
		};
	}

	private static void Write(ClientSession session, string direction, ushort opcode, string name, string state, ushort seq, int wireBytes, byte[] payload, string detail)
	{
		string text = ((payload.Length == 0) ? "<vacío>" : Convert.ToHexString(payload.AsSpan(0, Math.Min(payload.Length, 512))));
		if (payload.Length > 512)
		{
			text += "…";
		}
		_003C_003Ey__InlineArray11<object> buffer = default(_003C_003Ey__InlineArray11<object>);
		global::_003CPrivateImplementationDetails_003E.InlineArrayElementRef<_003C_003Ey__InlineArray11<object>, object>(ref buffer, 0) = DateTime.Now;
		global::_003CPrivateImplementationDetails_003E.InlineArrayElementRef<_003C_003Ey__InlineArray11<object>, object>(ref buffer, 1) = direction;
		global::_003CPrivateImplementationDetails_003E.InlineArrayElementRef<_003C_003Ey__InlineArray11<object>, object>(ref buffer, 2) = session.Slot;
		global::_003CPrivateImplementationDetails_003E.InlineArrayElementRef<_003C_003Ey__InlineArray11<object>, object>(ref buffer, 3) = opcode;
		global::_003CPrivateImplementationDetails_003E.InlineArrayElementRef<_003C_003Ey__InlineArray11<object>, object>(ref buffer, 4) = name;
		global::_003CPrivateImplementationDetails_003E.InlineArrayElementRef<_003C_003Ey__InlineArray11<object>, object>(ref buffer, 5) = seq;
		global::_003CPrivateImplementationDetails_003E.InlineArrayElementRef<_003C_003Ey__InlineArray11<object>, object>(ref buffer, 6) = state;
		global::_003CPrivateImplementationDetails_003E.InlineArrayElementRef<_003C_003Ey__InlineArray11<object>, object>(ref buffer, 7) = wireBytes;
		global::_003CPrivateImplementationDetails_003E.InlineArrayElementRef<_003C_003Ey__InlineArray11<object>, object>(ref buffer, 8) = payload.Length;
		global::_003CPrivateImplementationDetails_003E.InlineArrayElementRef<_003C_003Ey__InlineArray11<object>, object>(ref buffer, 9) = detail;
		global::_003CPrivateImplementationDetails_003E.InlineArrayElementRef<_003C_003Ey__InlineArray11<object>, object>(ref buffer, 10) = text;
		string line = string.Format("{0:HH:mm:ss.fff} [{1}] slot={2} opcode=0x{3:X4} {4} seq={5} {6} wire={7}B payload={8}B {9} hex={10}", global::_003CPrivateImplementationDetails_003E.InlineArrayAsReadOnlySpan<_003C_003Ey__InlineArray11<object>, object>(in buffer, 11));
		BackgroundFileWriter.Append(FilePath, line);
	}
}
