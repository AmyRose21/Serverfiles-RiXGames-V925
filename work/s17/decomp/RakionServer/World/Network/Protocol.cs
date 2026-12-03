using System.Collections.Generic;

namespace RakionServer.World.Network;

public static class Protocol
{
	public static class Op
	{
		public const ushort Login = 12;

		public const ushort DisconnectNotify = 14;

		public const ushort FieldQuickEnter = 57;

		public const ushort FieldExit = 58;

		public const ushort FieldChat = 71;

		public const ushort FieldGameStagePoint = 83;

		public const ushort WorldEchoReply = 97;
	}

	public static class ClientVerifyMode
	{
		public const byte Md5_2 = 1;

		public const byte LoginBypass = 4;

		public const byte FieldBypass = 5;
	}

	public static class DiscReason
	{
		public const byte ServerLocked = 18;

		public const byte SlotInUse = 19;

		public const byte Field2TooLong = 20;

		public const byte Field3TooLong = 21;

		public const byte UnknownOpcode = 201;
	}

	public static class LoginError
	{
		public const byte Category = 3;

		public const byte Main = 12;

		public const byte SubInvalidCredential = 1;

		public const byte SubAccountInUse = 2;

		public const byte SubHashMismatch = 8;

		public const byte SubServerFull = 10;
	}

	public static class LoginLimits
	{
		public const int UserIdMax = 32;

		public const int Field2Max = 16;

		public const int Field3Max = 20;
	}

	public static class SubType
	{
		public const ushort LoginComplete = 2;

		public const ushort Disconnect = 4;
	}

	public static class Ipc
	{
		public const byte RequestServerInfo = 0;

		public const byte ResponseServerInfo = 2;

		public const ushort OpServerInfo = 257;

		public const ushort OpServerConn = 1025;
	}

	public static readonly IReadOnlyDictionary<int, string> KnownOpcodes = new Dictionary<int, string>
	{
		[1] = "h01",
		[2] = "h02",
		[3] = "h03",
		[4] = "h04",
		[5] = "h05",
		[8] = "h08",
		[9] = "h09",
		[10] = "h0a",
		[11] = "h0b",
		[12] = "Login",
		[14] = "DisconnectNotify",
		[15] = "h0f",
		[16] = "h10",
		[18] = "h12",
		[19] = "h13",
		[20] = "h14",
		[21] = "h15",
		[22] = "h16",
		[23] = "h17",
		[24] = "h18",
		[25] = "h19",
		[26] = "h1a",
		[27] = "h1b",
		[28] = "h1c",
		[30] = "h1e",
		[32] = "h20",
		[34] = "h22",
		[41] = "h29",
		[42] = "h2a",
		[44] = "h2c",
		[45] = "h2d",
		[46] = "h2e",
		[47] = "h2f",
		[49] = "h31",
		[50] = "h32",
		[51] = "h33",
		[52] = "h34",
		[53] = "h35",
		[54] = "h36",
		[56] = "h38",
		[57] = "h39",
		[58] = "h3a",
		[59] = "h3b",
		[61] = "h3d",
		[62] = "h3e",
		[63] = "h3f",
		[64] = "h40",
		[65] = "h41",
		[66] = "h42",
		[67] = "h43",
		[69] = "h45",
		[70] = "FieldGameExit",
		[71] = "FieldChat",
		[72] = "FieldGameRoundStart",
		[74] = "h4a",
		[75] = "h4b",
		[76] = "h4c",
		[77] = "h4d",
		[79] = "FieldQuickEnter",
		[80] = "h50",
		[83] = "FieldGameStagePoint",
		[86] = "h56",
		[87] = "h57",
		[89] = "h59",
		[90] = "h5a",
		[91] = "h5b",
		[93] = "h5d",
		[94] = "h5e",
		[96] = "h60",
		[97] = "WorldEchoReply",
		[98] = "h62",
		[100] = "h64",
		[101] = "h65",
		[107] = "h6b",
		[108] = "h6c",
		[109] = "h6d",
		[110] = "h6e",
		[111] = "h6f",
		[112] = "h70",
		[113] = "h71",
		[114] = "h72",
		[115] = "h73",
		[116] = "h74",
		[117] = "h75",
		[118] = "h76",
		[119] = "ServerInfoDump",
		[120] = "ClanMembersQuery",
		[121] = "DisconnectNotText"
	};

	public static string OpName(int op)
	{
		if (!KnownOpcodes.TryGetValue(op, out string value))
		{
			return $"op0x{op:x2}";
		}
		return value;
	}
}
