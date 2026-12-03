using System;
using System.Buffers.Binary;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;

namespace RakionServer.World.BotEngine;

internal static class BotEngineFrameCodec
{
	public static byte[] EncodeRequest(BotEngineProtocol.MessageType type, uint correlationId, ReadOnlySpan<byte> payload)
	{
		if (payload.Length > 4096)
		{
			throw new ArgumentOutOfRangeException("payload");
		}
		byte[] array = new byte[20 + payload.Length];
		Span<byte> destination = array.AsSpan(0, 20);
		BinaryPrimitives.WriteUInt32LittleEndian(destination, 1212305999u);
		ref Span<byte> reference = ref destination;
		BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(4, reference.Length - 4), 7);
		reference = ref destination;
		BinaryPrimitives.WriteUInt16LittleEndian(reference.Slice(6, reference.Length - 6), (ushort)type);
		reference = ref destination;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(8, reference.Length - 8), (uint)payload.Length);
		reference = ref destination;
		BinaryPrimitives.WriteUInt32LittleEndian(reference.Slice(12, reference.Length - 12), correlationId);
		payload.CopyTo(array.AsSpan(20));
		return array;
	}

	public static byte[] EncodeLoadField(uint fieldId, ushort maximumBots, byte mapId, byte mode, string worldName)
	{
		byte[] array = EncodeWorldName(worldName);
		bool flag = fieldId == 0 || maximumBots == 0;
		if (!flag)
		{
			bool flag2 = ((mapId < 200 || mapId > 213) ? true : false);
			flag = flag2;
		}
		bool flag3 = flag;
		if (!flag3)
		{
			bool flag2 = ((mode < 1 || mode > 4) ? true : false);
			flag3 = flag2;
		}
		if (flag3 || array.Length == 0 || array.Length >= 260)
		{
			throw new ArgumentException("LoadField tiene valores no válidos.");
		}
		byte[] array2 = new byte[268];
		BinaryPrimitives.WriteUInt32LittleEndian(array2, fieldId);
		BinaryPrimitives.WriteUInt16LittleEndian(array2.AsSpan(4), maximumBots);
		array2[6] = mapId;
		array2[7] = mode;
		array.CopyTo(array2.AsSpan(8));
		return array2;
	}

	public static byte[] EncodeAddBot(BotEngineBotRequest request)
	{
		byte[] source = EncodePlayerText(request.Name, 32, "Name");
		byte[] source2 = EncodePlayerText(request.Species, 16, "Species");
		if (request.BotId == 0)
		{
			throw new ArgumentException("BotId no válido.", "request");
		}
		byte[] array = new byte[52];
		BinaryPrimitives.WriteUInt32LittleEndian(array, request.BotId);
		source.CopyTo(array.AsSpan(4));
		source2.CopyTo(array.AsSpan(36));
		return array;
	}

	public static byte[] EncodeTick(uint frameCount)
	{
		if ((frameCount > 100 || frameCount == 0) ? true : false)
		{
			throw new ArgumentOutOfRangeException("frameCount");
		}
		byte[] array = new byte[4];
		BinaryPrimitives.WriteUInt32LittleEndian(array, frameCount);
		return array;
	}

	public static byte[] EncodeSnapshot(uint botId)
	{
		if (botId == 0)
		{
			throw new ArgumentOutOfRangeException("botId");
		}
		byte[] array = new byte[4];
		BinaryPrimitives.WriteUInt32LittleEndian(array, botId);
		return array;
	}

	public static byte[] EncodeInput(uint botId, BotEngineInput input)
	{
		bool flag = input.HasFlag(BotEngineInput.Forward) && input.HasFlag(BotEngineInput.Backward);
		bool flag2 = input.HasFlag(BotEngineInput.Left) && input.HasFlag(BotEngineInput.Right);
		if (botId == 0 || ((uint)input & 0xFFFFFFC0u) != 0 || flag || flag2)
		{
			throw new ArgumentException("Input del Bot Engine no válido.");
		}
		byte[] array = new byte[8];
		BinaryPrimitives.WriteUInt32LittleEndian(array, botId);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(4), (uint)input);
		return array;
	}

	public static byte[] EncodeAim(BotEngineAim aim)
	{
		if (aim.BotId == 0 || !float.IsFinite(aim.X) || !float.IsFinite(aim.Y) || !float.IsFinite(aim.Z))
		{
			throw new ArgumentException("Alvo del Bot Engine no válido.", "aim");
		}
		byte[] array = new byte[16];
		BinaryPrimitives.WriteUInt32LittleEndian(array, aim.BotId);
		BinaryPrimitives.WriteSingleLittleEndian(array.AsSpan(4), aim.X);
		BinaryPrimitives.WriteSingleLittleEndian(array.AsSpan(8), aim.Y);
		BinaryPrimitives.WriteSingleLittleEndian(array.AsSpan(12), aim.Z);
		return array;
	}

	public static byte[] EncodeLifecycle(uint botId, BotEngineLifecycle state)
	{
		bool flag = botId == 0;
		if (!flag)
		{
			bool flag2 = state - 1 <= BotEngineLifecycle.Alive;
			flag = !flag2;
		}
		if (flag)
		{
			throw new ArgumentException("Lifecycle del Bot Engine no válido.");
		}
		byte[] array = new byte[8];
		BinaryPrimitives.WriteUInt32LittleEndian(array, botId);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(4), (uint)state);
		return array;
	}

	public static byte[] EncodeDamageReaction(uint botId, byte attackerSeat)
	{
		if (botId == 0 || attackerSeat >= 20)
		{
			throw new ArgumentException("Reação de dano del Bot Engine no válida.");
		}
		byte[] array = new byte[8];
		BinaryPrimitives.WriteUInt32LittleEndian(array, botId);
		BinaryPrimitives.WriteUInt32LittleEndian(array.AsSpan(4), attackerSeat);
		return array;
	}

	private static byte[] EncodeWorldName(string worldName)
	{
		if (!worldName.StartsWith("LevelsSV\\", StringComparison.Ordinal) || !worldName.EndsWith(".wld", StringComparison.OrdinalIgnoreCase) || worldName.Contains("..", StringComparison.Ordinal))
		{
			throw new ArgumentException("Ruta de mundo no válido.", "worldName");
		}
		for (int i = 0; i < worldName.Length; i++)
		{
			if (worldName[i] > '\u007f')
			{
				throw new ArgumentException("Ruta de mundo debe usar ASCII.", "worldName");
			}
		}
		return Encoding.ASCII.GetBytes(worldName);
	}

	private static byte[] EncodePlayerText(string value, int capacity, string parameter)
	{
		if (string.IsNullOrWhiteSpace(value) || value.Any((char character) => (character < ' ' || character > '~') ? true : false))
		{
			throw new ArgumentException("Texto de player no válido.", parameter);
		}
		byte[] bytes = Encoding.ASCII.GetBytes(value);
		if (bytes.Length >= capacity)
		{
			throw new ArgumentException("Texto de player excede o contrato.", parameter);
		}
		return bytes;
	}

	public static async ValueTask<BotEngineFrame> ReadResponseAsync(Stream stream, BotEngineProtocol.MessageType expectedType, uint expectedCorrelation, CancellationToken cancellationToken)
	{
		byte[] header = new byte[20];
		await ReadExactlyAsync(stream, header, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		ValidateResponseHeader(header, expectedType, expectedCorrelation);
		int num = checked((int)BinaryPrimitives.ReadUInt32LittleEndian(header.AsSpan(8)));
		byte[] payload = new byte[num];
		await ReadExactlyAsync(stream, payload, cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
		return new BotEngineFrame(expectedType, expectedCorrelation, (BotEngineProtocol.Status)BinaryPrimitives.ReadUInt32LittleEndian(header.AsSpan(16)), payload);
	}

	private static void ValidateResponseHeader(ReadOnlySpan<byte> header, BotEngineProtocol.MessageType expectedType, uint expectedCorrelation)
	{
		uint num = BinaryPrimitives.ReadUInt32LittleEndian(header);
		ref ReadOnlySpan<byte> reference = ref header;
		ushort num2 = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(4, reference.Length - 4));
		reference = ref header;
		ushort num3 = BinaryPrimitives.ReadUInt16LittleEndian(reference.Slice(6, reference.Length - 6));
		reference = ref header;
		uint num4 = BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(8, reference.Length - 8));
		reference = ref header;
		uint num5 = BinaryPrimitives.ReadUInt32LittleEndian(reference.Slice(12, reference.Length - 12));
		if (num != 1212305999 || num2 != 7 || (uint)num3 != (uint)(expectedType | (BotEngineProtocol.MessageType)32768) || num5 != expectedCorrelation || num4 > 4096)
		{
			throw new InvalidDataException("Respuesta no válida del Bot Engine Host.");
		}
	}

	private static async ValueTask ReadExactlyAsync(Stream stream, Memory<byte> buffer, CancellationToken cancellationToken)
	{
		int num2;
		for (int offset = 0; offset < buffer.Length; offset += num2)
		{
			int num = offset;
			num2 = await stream.ReadAsync(buffer.Slice(num, buffer.Length - num), cancellationToken).ConfigureAwait(continueOnCapturedContext: false);
			if (num2 == 0)
			{
				throw new EndOfStreamException("Bot Engine Host encerrou o pipe durante um frame.");
			}
		}
	}
}
