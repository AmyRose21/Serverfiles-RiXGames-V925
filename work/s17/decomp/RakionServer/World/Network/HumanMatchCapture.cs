using System;
using System.Buffers.Binary;
using System.IO;
using System.Net;
using System.Text;
using System.Text.Json;
using RakionServer.Common;

namespace RakionServer.World.Network;

internal static class HumanMatchCapture
{
	private sealed record CapturePayload(string Channel, string Direction, ushort Type, byte[] Bytes, string Detail);

	private sealed record CaptureEvent(DateTimeOffset Utc, long Tick, string Channel, string Direction, int Field, byte Seat, string Status, string Type, int Length, string Detail, string Hex);

	private const int MarkerRefreshMilliseconds = 500;

	private static readonly object Sync = new object();

	private static readonly JsonSerializerOptions JsonOptions = new JsonSerializerOptions
	{
		PropertyNamingPolicy = JsonNamingPolicy.CamelCase
	};

	private static readonly string DefaultMarkerPath = Path.Combine(Path.GetTempPath(), "openrakion-human-match.active");

	private static string _markerPath = DefaultMarkerPath;

	private static long _nextRefreshMs;

	private static string _outputPath = "";

	private static string _failedPath = "";

	private static StreamWriter? _writer;

	internal static void UseMarker(string? markerPath)
	{
		lock (Sync)
		{
			CloseWriter();
			_markerPath = markerPath ?? DefaultMarkerPath;
			_outputPath = "";
			_failedPath = "";
			_nextRefreshMs = 0L;
		}
	}

	public static void RecordClientFrame(ClientSession session, ushort opcode, byte[] payload)
	{
		Record(session, new CapturePayload("TCP", "C2S", opcode, payload, $"opcode=0x{opcode:X4}"));
	}

	public static void RecordServerFrame(ClientSession session, byte[] plaintext)
	{
		if (plaintext.Length >= 2)
		{
			ushort num = BinaryPrimitives.ReadUInt16LittleEndian(plaintext);
			Record(session, new CapturePayload("TCP", "S2C", num, plaintext.AsSpan(2).ToArray(), $"opcode=0x{num:X4}"));
		}
	}

	public static void RecordFieldMessage(ClientSession session, ushort messageType, byte[] payload)
	{
		Record(session, new CapturePayload("TCP", "S2C", messageType, payload, $"fieldMessage=0x{messageType:X4}"));
	}

	internal static bool IsActive()
	{
		lock (Sync)
		{
			RefreshOutput();
			return _writer != null;
		}
	}

	public static void RecordUdp(ClientSession? session, IPEndPoint from, byte[] packet)
	{
		if (IsActive())
		{
			ushort value = (ushort)((packet.Length >= 2) ? BinaryPrimitives.ReadUInt16LittleEndian(packet) : 0);
			Write(new CaptureEvent(DateTimeOffset.UtcNow, Environment.TickCount64, "UDP", "C2S", session?.FieldId ?? (-1), session?.FieldSeat ?? byte.MaxValue, session?.Status.ToString() ?? "Unauthenticated", $"0x{value:X4}", packet.Length, $"from={from} {DescribeUdp(packet)}", Convert.ToHexString(packet)));
		}
	}

	private static void Record(ClientSession session, CapturePayload payload)
	{
		if (session.GameInfoId > 0 && session.FieldId >= 0)
		{
			Write(new CaptureEvent(DateTimeOffset.UtcNow, Environment.TickCount64, payload.Channel, payload.Direction, session.FieldId, session.FieldSeat, session.Status.ToString(), $"0x{payload.Type:X4}", payload.Bytes.Length, payload.Detail, Convert.ToHexString(payload.Bytes)));
		}
	}

	private static void Write(CaptureEvent value)
	{
		lock (Sync)
		{
			RefreshOutput();
			if (_writer == null)
			{
				return;
			}
			try
			{
				_writer.WriteLine(JsonSerializer.Serialize(value, JsonOptions));
				_writer.Flush();
			}
			catch (Exception ex) when (IsCaptureFailure(ex))
			{
				Disable(_outputPath, ex);
			}
		}
	}

	private static void RefreshOutput()
	{
		long tickCount = Environment.TickCount64;
		if (tickCount < _nextRefreshMs)
		{
			return;
		}
		_nextRefreshMs = tickCount + 500;
		string text = ReadCaptureDirectory();
		string text2 = ((text.Length == 0) ? "" : Path.Combine(text, "server_match.jsonl"));
		if (string.Equals(text2, _outputPath, StringComparison.OrdinalIgnoreCase))
		{
			return;
		}
		CloseWriter();
		_outputPath = text2;
		if (text2.Length != 0)
		{
			try
			{
				Directory.CreateDirectory(text);
				_writer = new StreamWriter(new FileStream(text2, FileMode.Append, FileAccess.Write, FileShare.Read), new UTF8Encoding(encoderShouldEmitUTF8Identifier: false));
			}
			catch (Exception ex) when (IsCaptureFailure(ex))
			{
				Disable(text2, ex);
				return;
			}
			_failedPath = "";
			Log.Info("capture", "captura humano x humano activa en {0}", text2);
		}
	}

	private static void Disable(string output, Exception ex)
	{
		CloseWriter();
		_outputPath = "";
		if (!string.Equals(output, _failedPath, StringComparison.OrdinalIgnoreCase))
		{
			_failedPath = output;
			Log.Warn("capture", "captura humano x humano suspendida ({0}): {1}", output, ex.Message);
		}
	}

	private static void CloseWriter()
	{
		StreamWriter writer = _writer;
		_writer = null;
		try
		{
			writer?.Dispose();
		}
		catch (Exception ex) when (IsCaptureFailure(ex))
		{
		}
	}

	private static bool IsCaptureFailure(Exception ex)
	{
		if (ex is IOException || ex is UnauthorizedAccessException || ex is ArgumentException || ex is NotSupportedException)
		{
			return true;
		}
		return false;
	}

	private static string ReadCaptureDirectory()
	{
		try
		{
			if (!File.Exists(_markerPath))
			{
				return "";
			}
			string text = File.ReadAllText(_markerPath).Trim();
			return (text.Length == 0) ? "" : Path.GetFullPath(text);
		}
		catch (Exception ex) when (IsCaptureFailure(ex))
		{
			return "";
		}
	}

	private static string DescribeUdp(ReadOnlySpan<byte> packet)
	{
		if (packet.Length < 2)
		{
			return "datagram truncado";
		}
		if (!GameplayActionDatagram.TryParseMove(packet, out var action))
		{
			if (!GameplayActionDatagram.TryParseSync(packet, out var action2))
			{
				if (!GameplayActionDatagram.TryParseAnimation(packet, out var action3))
				{
					if (!GameplayPeerDatagramCodec.TryParseEntityEvent(packet, out var value))
					{
						return $"datagram type=0x{BinaryPrimitives.ReadUInt16LittleEndian(packet):X4}";
					}
					return $"event seq={value.Sequence} seat={value.SenderSeat} id=0x{value.EventId:X8} primary={value.PrimaryEntitySeat} secondary={value.SecondaryEntitySeat}";
				}
				return $"animation seq={action3.Header.Sequence} seat={action3.Header.SourceSlot} kind={action3.Kind} args={action3.Argument0:X2}/{action3.Argument1:X2}/{action3.Argument2:X2}";
			}
			return $"sync seq={action2.Header.Sequence} seat={action2.Header.SourceSlot} life={action2.LifeState} animator={action2.AnimatorValue} control={action2.ControlMode}/{action2.ControlDetail}";
		}
		return $"move seq={action.Header.Sequence} seat={action.Header.SourceSlot} pos={action.PositionX}/{action.PositionY}/{action.PositionZ} heading={action.AngleWord} state={action.State} action={action.ActionCode}";
	}
}
